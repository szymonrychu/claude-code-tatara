"""Harness-neutral hook core.

Every harness (Claude Code, Copilot, Cursor, Codex, Gemini CLI, Antigravity)
delivers a different hook payload. The entry points normalize that payload into
a `NormalizedEvent`, call `decide(hook, event)`, and render the returned
`Decision` in their harness's own output shape. The guard logic lives here
once, so every harness gets the same rules.

Guards deny, they never ask: `ask` is unsupported or unenforced in several
harnesses, so `Decision` refuses it.

Stdlib only, and runnable by the system python 3 (3.9+) that hook processes get.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .apply_patch import PATCH_KEYS, patch_added_lines

EVENTS = ("pre-tool", "post-tool")
TOOL_KINDS = ("shell", "edit", "write", "read", "other")
ACTIONS = ("allow", "deny")


@dataclass
class NormalizedEvent:
    """One hook invocation, independent of the harness that sent it."""

    event: str
    tool_kind: str
    command: str = ""
    paths: list[str] = field(default_factory=list)
    cwd: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.event not in EVENTS:
            raise ValueError(f"unknown event {self.event!r}; expected one of {EVENTS}")
        if self.tool_kind not in TOOL_KINDS:
            raise ValueError(f"unknown tool_kind {self.tool_kind!r}; expected one of {TOOL_KINDS}")


@dataclass(frozen=True)
class Decision:
    """What the harness should do: `allow` or `deny` a tool call."""

    action: str
    reason: str = ""

    def __post_init__(self) -> None:
        if self.action not in ACTIONS:
            raise ValueError(f"unknown action {self.action!r}; expected one of {ACTIONS}")


ALLOW = Decision("allow")


# --- Claude Code payloads -------------------------------------------------

CLAUDE_TOOL_KINDS = {
    "Bash": "shell",
    "Edit": "edit",
    "MultiEdit": "edit",
    "NotebookEdit": "edit",
    "Write": "write",
    "Read": "read",
}


def from_claude_payload(payload: Any, event: str, default_kind: str = "other") -> NormalizedEvent:
    """Normalize a Claude Code hook payload.

    `default_kind` is used when the payload carries no `tool_name` (the hook's
    matcher already guarantees the tool). Anything malformed yields an event
    with no command and no paths, which every guard allows.
    """
    data = payload if isinstance(payload, dict) else {}
    tool_name = data.get("tool_name")
    if isinstance(tool_name, str) and tool_name:
        tool_kind = CLAUDE_TOOL_KINDS.get(tool_name, "other")
    else:
        tool_kind = default_kind
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    command = tool_input.get("command")
    path = tool_input.get("file_path") or tool_input.get("notebook_path")
    cwd = data.get("cwd")
    return NormalizedEvent(
        event=event,
        tool_kind=tool_kind,
        command=command if isinstance(command, str) else "",
        paths=[path] if isinstance(path, str) and path else [],
        cwd=cwd if isinstance(cwd, str) else "",
        raw=data,
    )


# --- guard-bash -------------------------------------------------------------
#
# Destructive or policy-violating shell commands. Unlike a settings.json `deny`
# entry, this inspects each segment of a compound command, so
# `foo && terraform destroy` is caught the same as a bare `terraform destroy`.
# Policy sources: the plugin's own rules/terraform.md and rules/sops.md.

# Split a compound command into the individual commands it will run.
# Deliberately naive about quoting edge cases: over-splitting only means we
# inspect more segments than strictly necessary, which is the safe direction.
SEPARATORS = re.compile(r"(?:\|\||&&|;|\||\n)")

# (pattern, reason). Patterns are matched against each stripped segment.
KUBECTL_BULK_REASON = (
    "Bulk / cluster-scoped kubectl delete is blocked. Delete a single "
    "named namespaced resource, or run this one yourself. An exact-command Go "
    "approval allows it: file orchestrator_approval_ask whose subject is this exact "
    "single command line (no pipes, no &&), then rerun it. After a plugin upgrade, "
    "restart the session before the new guard loads."
)
KUBECTL_SECRET_READ_REASON = (
    "Printing Kubernetes Secret values is blocked (a printed value is a leak). List names "
    "only: `kubectl get secrets -o name` or `-o custom-columns=NAME:.metadata.name`. "
    "See rules/secrets-model.md."
)
_KUBECTL = r"^(?:mise\s+exec\b[^|;&]*?--\s+)?(?:\S*/)?kubectl\b"
_SECRET_RESOURCE = re.compile(r"secrets?(?:\.[\w.-]*)?(?:/.*)?$")
_VALUE_FLAGS = frozenset(
    "-n --namespace --context --cluster --user --kubeconfig -l --selector --field-selector "
    "-o --output -L --label-columns --sort-by --template".split()
)
_VALUE_FORMATS = ("yaml", "json", "go-template", "template", "custom-columns-file")


class _KubectlSecretRead:
    """Matches one segment that prints Secret values with `kubectl get` or `describe`.

    describe is denied on the resource type alone; get also needs a value-printing format.
    """

    def __init__(self, verb: str):
        self.verb = verb

    @staticmethod
    def _output_format(args: list[str]) -> str:
        for i, tok in enumerate(args):
            if tok in ("-o", "--output") and i + 1 < len(args):
                return args[i + 1]
            if tok.startswith("--output="):
                return tok[len("--output=") :]
            if tok.startswith("-o") and not tok.startswith("--"):
                return tok[2:].lstrip("=")
        return ""

    @staticmethod
    def _resource_type(args: list[str]) -> str:
        """First positional token (TYPE[,TYPE] or TYPE/NAME), skipping flags and their values."""
        skip = False
        for tok in args:
            if skip:
                skip = False
            elif tok.startswith("-"):
                skip = tok in _VALUE_FLAGS
            else:
                return tok
        return ""

    def search(self, seg: str) -> bool:
        toks = seg.replace('"', "").replace("'", "").split()
        kube = next((i for i, t in enumerate(toks) if t.rsplit("/", 1)[-1] == "kubectl"), None)
        if kube is None or self.verb not in toks[kube:]:
            return False
        args = toks[toks.index(self.verb, kube) + 1 :]
        rtype = self._resource_type(args)
        if not any(_SECRET_RESOURCE.match(p) for p in rtype.split(",")):
            return False
        if self.verb == "describe":
            return True
        if any(t == "--template" or t.startswith("--template=") for t in args):
            return True
        fmt = self._output_format(args)
        if fmt.startswith("custom-columns="):
            return ".data" in fmt or ".stringData" in fmt
        return fmt.startswith(_VALUE_FORMATS) or fmt.startswith("jsonpath")


APPROVAL_MAX_AGE = timedelta(hours=24)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_APPROVALS_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def _fetch_answered_approvals() -> list:
    """Answered approvals of this session from the orchestrator; [] when unconfigured."""
    url, token, sid = (
        os.environ.get(k) for k in ("ORCH_AGENT_URL", "ORCH_AGENT_TOKEN", "ORCH_SESSION_ID")
    )
    if not (url and token and sid):
        return []
    req = urllib.request.Request(
        f"{url.rstrip('/')}/agent/v1/approvals?status=answered&limit=200",
        headers={"Authorization": f"Bearer {token}", "X-Orch-Session": sid},
    )
    with _APPROVALS_OPENER.open(req, timeout=3) as resp:
        return json.load(resp)["items"]


def _approved_by(cmd: str) -> str:
    """Id of a recent user-given Go approval whose subject is exactly `cmd`, else ''.

    Never raises: any failure means no approval. Chat answers are recorded by the
    agent itself, so they prove nothing.
    """
    try:
        now = datetime.now(timezone.utc)
        for item in _fetch_answered_approvals():
            when = datetime.fromisoformat(str(item["answered_at"]).replace("Z", "+00:00"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            if (
                item["subject"] == cmd
                and item["status"] == "answered"
                and item["answer"]["choice"] == 0
                and item.get("answered_via") != "chat"
                and timedelta(0) <= now - when <= APPROVAL_MAX_AGE
            ):
                return str(item["id"])
    except Exception:
        pass
    return ""


RULES = [
    # --- terraform ------------------------------------------------------
    (
        r"^terraform\s+(.*\s)?destroy\b",
        "terraform destroy is never run from an agent session. Target the "
        "specific resource with `terraform state rm` review + a plan, or run "
        "it yourself.",
    ),
    (
        r"^terraform\s+apply\b(?![^#]*\b(?:tfplan|\.plan|plan\.out)\b)",
        "terraform apply requires a saved plan file (rules/terraform.md: "
        "always plan before apply). Run `terraform plan -out=tfplan`, show me "
        "the diff, then `terraform apply tfplan`.",
    ),
    (
        r"^terraform\s+(state\s+rm|force-unlock|workspace\s+delete)\b",
        "terraform state surgery is destructive and unversioned. Show me the "
        "command and let me run it.",
    ),
    # --- sops -----------------------------------------------------------
    (
        r"^sops(?=\s|$)(?!.*sops-secret-helper)",
        "Raw sops is blocked (rules/sops.md): decrypting to stdout leaks "
        "secrets into the transcript. Use the project's secret helper (the "
        "workbench-secrets pack's sops-secret-helper skill when enabled).",
    ),
    # --- helm / helmfile ------------------------------------------------
    (
        r"^helmfile\s+(.*\s)?destroy\b",
        "helmfile destroy tears down live releases. Use `helmfile diff`; "
        "destroy is a manual operation.",
    ),
    (r"^helm\s+uninstall\b", "helm uninstall removes a live release. Run it yourself."),
    # --- kubernetes -----------------------------------------------------
    (
        r"^kubectl\s+delete\b.*(--all\b|\bns\b|\bnamespace\b|\bpv\b|"
        r"\bpersistentvolume|\bcrd\b|\bcustomresourcedefinition)",
        KUBECTL_BULK_REASON,
    ),
    # --- git ------------------------------------------------------------
    (
        r"^git\s+push\b.*(--force(?!-with-lease)\b|\s-f\b)",
        "Force push without --force-with-lease is blocked. Use "
        "`git push --force-with-lease` if you really need to rewrite.",
    ),
    (
        r"^git\s+stash\s+(pop|drop|clear)\b",
        "The stash stack is shared state, and a nested or sibling agent in the "
        "same checkout can be holding an entry you did not create. Popping the "
        "top of a stack you do not own silently destroys someone else's work. "
        "Run `git stash list`, identify the entry, then `git stash apply "
        "stash@{n}` (non-destructive) and drop it explicitly once verified.",
    ),
    (
        r"^git\s+(reset\s+--hard|clean\s+-[a-z]*f[a-z]*d|"
        r"checkout\b[^|;&]*\s--\s|restore\b)",
        "This discards uncommitted work irreversibly, and a file-scoped restore "
        "is exactly as destructive as a whole-tree one - it has already cost an "
        "uncommitted fix in this workbench. If you meant to undo your own edit, "
        "check `git status` and `git diff` first, then name what you are "
        "discarding. If you meant to switch branches, use `git checkout <branch>` "
        "or `git switch` without the `--` separator.",
    ),
    # --- filesystem -----------------------------------------------------
    (
        r"^(sudo\s+)?rm\s+(-[a-zA-Z]*r[a-zA-Z]*\s+)?.*(/|~)\s*$",
        "rm -rf on a root-ish path is blocked.",
    ),
    # --- kubernetes secret values ---------------------------------------
    (_KubectlSecretRead("get"), KUBECTL_SECRET_READ_REASON),
    (_KubectlSecretRead("describe"), KUBECTL_SECRET_READ_REASON),
]

COMPILED = [(re.compile(p) if isinstance(p, str) else p, r) for p, r in RULES]

# --- idle no-op / polling loops ------------------------------------------
#
# A peer-session token review found 2,108 Bash calls in one session that were
# bare `true` / `echo waiting` / `sleep 1` used to poll or wait out a
# background task - 504M cache-read tokens burned re-sending an unchanged
# context on every one of those turns. A command whose every top-level
# segment is one of these is not doing work; it is holding the turn open.
IDLE_NOOP_REASON = (
    "This looks like an idle wait, not work: end the turn instead. Use "
    "run_in_background for a long command, Monitor to stream a background "
    "process, or a bounded until-loop that checks a real condition (never a "
    "bare sleep/true/: /echo waiting)."
)

# A command containing a bounded loop construct is exempt: `sleep` inside
# `until ...; do sleep N; done` is the polling primitive itself, not idle.
LOOP_CONSTRUCT = re.compile(r"\b(?:until|while)\b")

_IDLE_NOOP_SEGMENT = re.compile(
    r"^(?:"
    r"true"
    r"|:"
    r"|sleep\s+[0-9]+(?:\.[0-9]+)?"
    r"|echo\s+(?:-[a-zA-Z]+\s+)*"
    r"""['"]?(?:waiting|idle|polling|still\s+waiting|\.\.\.)[.\s'"]*"""
    r")$",
    re.IGNORECASE,
)


def segments(cmd: str) -> Iterator[str]:
    for raw in SEPARATORS.split(cmd):
        seg = raw.strip()
        # strip leading env assignments and common prefixes so `FOO=1 sudo
        # terraform destroy` still matches the `terraform` rule
        while seg:
            head = seg.split(None, 1)
            if len(head) == 2 and (
                re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", head[0])
                or head[0] in ("sudo", "command", "nohup", "time", "env", "eval")
            ):
                seg = head[1].strip()
            else:
                break
        if seg:
            yield seg


def is_idle_noop(cmd: str) -> bool:
    if LOOP_CONSTRUCT.search(cmd):
        return False
    segs = list(segments(cmd))
    if not segs:
        return False
    return all(_IDLE_NOOP_SEGMENT.match(seg) for seg in segs)


_ARG = r"""(?:"[^"]*"|'[^']*'|\S+)"""
_GIT_GLOBALS = re.compile(
    r"^git(?:\s+(?:-[Cc]\s+"
    + _ARG
    + r"|--(?:git-dir|work-tree|namespace|exec-path)(?:=|\s+)"
    + _ARG
    + r"|--(?:no-pager|paginate|bare|no-replace-objects|literal-pathspecs)|-[pP]))+\s+"
)
_TF_CHDIR = re.compile(r"^terraform\s+-chdir(?:=|\s+)" + _ARG + r"\s+")
_QUOTED = r"""("(?:[^"\\]|\\.)*"|'[^']*')"""
_SHELL_C = re.compile(
    r"(?:^|[\s;&|(])(?:ba|z|da|k)?sh\s+(?:-\w+\s+)*?-\w*c\s+"
    + _QUOTED
    + r"|(?:^|[\s;&|(])eval\s+"
    + _QUOTED
)
_MAX_DEPTH = 5


def _normalize(seg: str) -> str:
    """Drop git global options and terraform -chdir so the anchored rules see the subcommand."""
    seg = _GIT_GLOBALS.sub("git ", seg)
    return _TF_CHDIR.sub("terraform ", seg)


def _substitutions(cmd: str):
    """Inner text of every `$(...)` (balanced) and backtick substitution in cmd."""
    i = 0
    while i < len(cmd):
        if cmd.startswith("$(", i):
            depth, j = 1, i + 2
            while j < len(cmd) and depth:
                depth += (cmd[j] == "(") - (cmd[j] == ")")
                j += 1
            yield cmd[i + 2 : j - (1 if depth == 0 else 0)]
            i += 2
        elif cmd[i] == "`":
            j = cmd.find("`", i + 1)
            if j == -1:
                j = len(cmd)
            yield cmd[i + 1 : j]
            i = j + 1
        else:
            i += 1


def _wrapped(cmd: str):
    """Inner strings of `bash -c`/`sh -c`/`zsh -c`/`eval` with a quoted argument."""
    for m in _SHELL_C.finditer(cmd):
        quoted = m.group(1) or m.group(2)
        inner = quoted[1:-1]
        yield inner.replace('\\"', '"') if quoted[0] == '"' else inner


# Data-only commands, matched with re.fullmatch against the whole command (print) or its
# first line (heredoc openers). Anything else is checked as command text: fail closed.
_WORD = r"[A-Za-z_][A-Za-z0-9_]*"
_PATH = r"[A-Za-z0-9_./~-]+"
_TOKEN = r"[A-Za-z0-9_./:@%=-]+"
_INERT_QUOTED = r"""'[^']*'|"[^"$`\\]*\""""
_HEREDOC_OP = rf"<<(?P<tabs>-?) *(?P<q>['\"]?)(?P<word>{_WORD})(?P=q)"
# A redirect or tee target: a plain path, or one in single quotes.
_TARGET = rf"(?:{_PATH}|'{_PATH}')"
_TO_FILE = rf"(?: +>>? *{_TARGET})?"
# echo, printf (no options: -v assigns and evaluates subscripts) or cat of plain or inert
# quoted words, optionally into a file or tee.
_PRINT = re.compile(
    rf" *(?:echo|printf(?! +['\"]?-)|cat)(?: +(?:{_TOKEN}|{_INERT_QUOTED}))+"
    rf"(?:{_TO_FILE}| *\| *tee(?: +-a)?(?: +{_TARGET})*) *"
)
# A heredoc fed to cat, tee or a git commit/tag message on stdin, optionally after
# `cd PATH && ` and `mkdir -p PATH... && `.
_DATA_OPENER = re.compile(
    rf" *(?:cd +{_PATH} *&& *)?(?:mkdir +-p(?: +{_PATH})+ *&& *)?"
    rf"(?:cat|tee(?: +-a)?(?: +{_TARGET})+|git +(?:commit|tag)(?: +-[a-zA-Z]+)* +-F +-)"
    rf"{_TO_FILE} +{_HEREDOC_OP}{_TO_FILE} *"
)
# A `"$(cat <<EOF` message argument of git commit/tag, gh pr/issue/release, glab mr/issue/release.
_MESSAGE_OPENER = re.compile(
    rf"(?P<prefix> *(?:git +(?:commit|tag)(?: +-[a-zA-Z]+)* +(?:-m|--message)[ =]"
    rf"|(?:gh +(?:pr|issue|release)|glab +(?:mr|issue|release)) +[a-z-]+"
    rf"(?: +--?[a-z-]+(?: +(?:{_TOKEN}|{_INERT_QUOTED}))?)*"
    rf" +--?(?:body|message|description|notes|title|m|b|d)[ =]))"
    rf"\"\$\( *cat +{_HEREDOC_OP} *"
)
# The line after a message heredoc terminator: the closing `)"` and plain arguments only.
_MESSAGE_CLOSE = re.compile(rf' *\)"(?P<args>(?: +{_TOKEN})*) *')


def _heredoc_text(cmd: str) -> tuple[str, list[str]]:
    """(text that runs, unquoted bodies whose substitutions run) for a data heredoc.

    Only a heredoc opened on the first line by _DATA_OPENER or _MESSAGE_OPENER, closed by a
    line that is exactly its word, is dropped; every other command is returned whole.
    """
    first, _, rest = cmd.partition("\n")
    m = _DATA_OPENER.fullmatch(first) or _MESSAGE_OPENER.fullmatch(first)
    if not m:
        return cmd, []
    lines = rest.split("\n")
    strip = "\t" if m["tabs"] else ""
    end = next((j for j, line in enumerate(lines) if line.lstrip(strip) == m["word"]), None)
    if end is None:
        return cmd, []
    body, after = lines[:end], lines[end + 1 :]
    # Bash may end the body at a line that only starts with the word (`EOF)` in $( ).
    if any(line.lstrip(strip).startswith(m["word"]) for line in body):
        return cmd, []
    # Unquoted, a trailing backslash joins lines, so bash may end the body earlier.
    if not m["q"] and any(line.endswith("\\") for line in body):
        return cmd, []
    if m.re is _MESSAGE_OPENER:
        close = _MESSAGE_CLOSE.fullmatch(after[0]) if after else None
        if not close:
            return cmd, []
        first, after = f"{m['prefix']}MESSAGE{close['args']}", after[1:]
    return "\n".join([first, *after]), [] if m["q"] else ["\n".join(body)]


def _executed_text(cmd: str) -> tuple[str, list[str]]:
    """(text that runs, heredoc bodies whose substitutions run) of a top-level command."""
    if "\r" in cmd:
        return cmd, []
    if _PRINT.fullmatch(cmd):
        return re.sub(_INERT_QUOTED, "''", cmd), []
    return _heredoc_text(cmd)


def guard_segments(cmd: str, depth: int = 0) -> Iterator[tuple[str, str]]:
    """Yield (original, normalized) segments, recursing into wrappers and substitutions.

    At the top level, quoted text of a lone print and the body of a data heredoc
    (_executed_text) are not commands; an unquoted body still runs its substitutions.
    """
    if depth > _MAX_DEPTH:
        return
    text, bodies = (cmd, []) if depth else _executed_text(cmd)
    inners = [*_wrapped(text), *_substitutions(text)]
    inners += [inner for body in bodies for inner in _substitutions(body)]
    for inner in inners:
        yield from guard_segments(inner, depth + 1)
    for seg in segments(text):
        yield seg, _normalize(seg)


EM_DASH = "\u2014"

_COMMIT_RE = re.compile(r"^git\s+commit\b")
_COMMIT_FILE_RE = re.compile(r"(?:^|\s)(?:-F|--file)(?:=|\s*)(?![-\s])(\S+)")
COMMIT_EM_DASH_REASON = (
    "the commit message contains an em dash (U+2014). Use a plain hyphen (-) instead and retry."
)


def _commit_has_em_dash(cmd: str, commit: str, cwd: str) -> bool:
    """True when the commit message carries U+2014.

    Inline (`-m`, heredoc, `$(cat <<EOF)`) messages are part of the command text.
    A `-F <file>` or `--file=<file>` message is read relative to the event cwd.
    `-F -` (stdin) and a file that is missing or unreadable are out of scope and pass.
    """
    if EM_DASH in cmd:
        return True
    match = _COMMIT_FILE_RE.search(commit)
    if not match:
        return False
    path = Path(match.group(1).strip("'\""))
    if not path.is_absolute():
        path = Path(cwd or ".") / path
    try:
        return EM_DASH in path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return False


# --- subagent wait and large read guards ----------------------------------------
#
# Same decisions and deny texts as the claude-code-wrapper tool_hygiene guards:
# a subagent (payload carries `agent_id`) never waits, and no agent reads a big
# text file whole. Context hygiene, not a security boundary: everything fails open.

WAIT_REASON = "Subagents do not wait: return your result now; the leader owns waiting."
LARGE_READ_REASON = (
    "This read is over {max_chars} bytes; read only the part you need: "
    "pass Read a `limit` (offset optional), or use Bash `sed -n a,bp <file>`."
)
READ_MAX_CHARS = 8000

_OPERATOR_CHARS = "();<>|&\n"
_COMMAND_START = {"do", "then", "else", "elif", "if", "while", "until", "{", "!", "time"}
_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_WAITS = {"sleep", "watch", "wait"}
_WRAPPERS = {
    "timeout", "nohup", "env", "command", "exec", "nice", "stdbuf", "xargs",
    "sudo", "setsid", "ionice",
}  # fmt: skip
_WRAPPER_ARG = re.compile(r"-.*|[A-Za-z_][A-Za-z0-9_]*=.*|\d+(\.\d+)?[smhd]?", re.S)
_SHELLS = {"bash", "sh"}
_PASS_THROUGH = {"cat", "less", "more", "tee"}
_NOT_TEXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".pdf", ".ipynb"}
_SNIFF_BYTES = 4096
_HEREDOC = re.compile(r"(?<!<)<<(?!<)(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
_COMMENT = re.compile(r"""('[^']*'|"(?:\\.|[^"\\])*"|\\.)|(?<![^\s();<>|&])#[^\n]*""", re.S)


def _strip_heredocs(command: str) -> str:
    """Drop heredoc bodies (data, not commands) up to their terminator line."""
    kept: list[str] = []
    pending: list[tuple[str, bool]] = []
    for line in command.split("\n"):
        if pending:
            word, tabs = pending[0]
            if (line.lstrip("\t") if tabs else line) == word:
                pending.pop(0)
            continue
        kept.append(line)
        pending = [(m.group(3), bool(m.group(1))) for m in _HEREDOC.finditer(line)]
    return "\n".join(kept)


def _tokens(command: str) -> list[str]:
    """Shell-ish tokens: words with quotes removed, operators (newline included) as tokens."""
    text = _COMMENT.sub(lambda m: m.group(1) or "", _strip_heredocs(command))
    lexer = shlex.shlex(text, posix=True, punctuation_chars=_OPERATOR_CHARS)
    lexer.commenters = ""
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    return list(lexer)


def _bash_tokens(tool_input: dict[str, Any]) -> list[str] | None:
    command = tool_input.get("command")
    if not isinstance(command, str):
        return None
    try:
        return _tokens(command)
    except ValueError:
        return None


def _is_operator(token: str) -> bool:
    return bool(token) and all(c in _OPERATOR_CHARS for c in token)


def _simple_commands(tokens: list[str]):
    words: list[str] = []
    for token in tokens:
        if _is_operator(token):
            if words:
                yield words
            words = []
        else:
            words.append(token)
    if words:
        yield words


def _shell_c_words(args: list[str], depth: int) -> list[str]:
    """Command words of `bash|sh [-flags] -c '<cmd>'`."""
    for i, arg in enumerate(args):
        if not arg.startswith("-") or arg.startswith("--"):
            return []
        if "c" in arg and i + 1 < len(args):
            try:
                return _command_words(_tokens(args[i + 1]), depth)
            except ValueError:
                return []
    return []


def _command_words(tokens: list[str], depth: int = 1) -> list[str]:
    """Basenames in command position, through keywords, VAR=x and wrapper prefixes."""
    words: list[str] = []
    for cmd in _simple_commands(tokens):
        i = 0
        while i < len(cmd):
            if _ASSIGNMENT.match(cmd[i]):
                i += 1
                continue
            word = cmd[i].rsplit("/", 1)[-1]
            words.append(word)
            i += 1
            if word in _WRAPPERS:
                while i < len(cmd) and _WRAPPER_ARG.fullmatch(cmd[i]):
                    i += 1
            elif word not in _COMMAND_START:
                if word in _SHELLS and depth:
                    words += _shell_c_words(cmd[i:], depth - 1)
                break
    return words


def _tool_parts(payload: Any) -> tuple[str, dict[str, Any]]:
    data = payload if isinstance(payload, dict) else {}
    tool_input = data.get("tool_input")
    return str(data.get("tool_name") or ""), tool_input if isinstance(tool_input, dict) else {}


def subagent_wait_reason(payload: dict[str, Any]) -> str | None:
    """Deny text for a subagent's waiting (Monitor, background Bash, sleep/watch/wait, loops)."""
    tool_name, tool_input = _tool_parts(payload)
    if not payload.get("agent_id") or tool_name not in ("Monitor", "Bash"):
        return None
    if tool_name == "Monitor" or tool_input.get("run_in_background") is True:
        return WAIT_REASON
    words = set(_command_words(_bash_tokens(tool_input) or []))
    loops = bool({"until", "while"} & words) and "do" in words
    return WAIT_REASON if words & _WAITS or loops else None


def _cat_targets(tokens: list[str]) -> list[str]:
    """Files of a leading `cat` that is unpiped or piped only into cat/less/more/tee."""
    if not tokens or tokens[0].rsplit("/", 1)[-1] != "cat":
        return []
    stages: list[list[str]] = [[]]
    for token in tokens[1:]:
        if token == "|":
            stages.append([])
        elif _is_operator(token):
            return []
        else:
            stages[-1].append(token)
    if any(not stage or stage[0] not in _PASS_THROUGH for stage in stages[1:]):
        return []
    targets: list[str] = []
    options = True
    for arg in stages[0]:
        if options and arg == "--":
            options = False
        elif not (options and arg.startswith("-")):
            targets.append(arg)
    return targets


def _read_targets(tool_name: str, tool_input: dict[str, Any]) -> list[str]:
    if tool_name == "Bash":
        return _cat_targets(_bash_tokens(tool_input) or [])
    path = tool_input.get("file_path")
    if tool_name != "Read" or not isinstance(path, str):
        return []
    if tool_input.get("limit") is not None or tool_input.get("pages") is not None:
        return []
    return [] if Path(path).suffix.lower() in _NOT_TEXT else [path]


def _text_size(path: str, cwd: Path) -> int:
    """Byte size of a readable regular text file; 0 for anything else (fails open)."""
    try:
        full = cwd / Path(path).expanduser()
        if not full.is_file():
            return 0
        with full.open("rb") as f:
            head = f.read(_SNIFF_BYTES)
            size = os.fstat(f.fileno()).st_size
    except (OSError, ValueError):
        return 0
    return 0 if b"\0" in head else size


def large_read_reason(payload: dict[str, Any], max_chars: int = READ_MAX_CHARS) -> str | None:
    """Deny text for a whole read (bare cat, Read without limit) of over max_chars of text."""
    tool_name, tool_input = _tool_parts(payload)
    targets = _read_targets(tool_name, tool_input)
    cwd = payload.get("cwd")
    root = Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()
    if not targets or sum(_text_size(t, root) for t in targets) <= max_chars:
        return None
    return LARGE_READ_REASON.format(max_chars=max_chars)


def _hygiene_reason(raw: dict[str, Any]) -> str | None:
    try:
        return subagent_wait_reason(raw) or large_read_reason(raw)
    except Exception:  # noqa: BLE001 - a hygiene bug must never block a tool call
        return None


def guard_bash(event: NormalizedEvent) -> Decision:
    """Deny destructive shell commands and idle no-op polls.

    Advisory guardrail against agent mistakes, not a security sandbox.
    """
    if event.event != "pre-tool":
        return ALLOW
    hygiene = _hygiene_reason(event.raw)
    if hygiene is not None:
        return Decision("deny", hygiene)
    cmd = event.command
    if event.tool_kind != "shell" or not cmd:
        return ALLOW
    for seg, norm in guard_segments(cmd):
        for pattern, reason in COMPILED:
            if pattern.search(norm):
                if reason is KUBECTL_BULK_REASON and (aid := _approved_by(cmd.strip())):
                    return Decision(
                        "allow", f"guard-bash: allowed by approval {aid}: `{cmd.strip()}`"
                    )
                return Decision("deny", f"guard-bash: `{seg}` - {reason}")
    commit = next((seg for seg, norm in guard_segments(cmd) if _COMMIT_RE.match(norm)), None)
    if commit is not None and _commit_has_em_dash(cmd, commit, event.cwd):
        return Decision("deny", f"guard-bash: `{commit}` - {COMMIT_EM_DASH_REASON}")
    if is_idle_noop(cmd):
        return Decision("deny", f"guard-bash: `{cmd.strip()}` - {IDLE_NOOP_REASON}")
    return ALLOW


# --- protect-files ----------------------------------------------------------
#
# Blocks edits to secrets, terraform state, .git internals and encrypted secret
# files.

# (glob matched against the basename, what is being protected)
BASENAME_PATTERNS = [
    ("*.tfstate", "terraform state"),
    ("*.tfstate.*", "terraform state"),
    ("id_rsa", "a private key"),
    ("id_ed25519", "a private key"),
    ("*.pem", "a private key"),
    ("*.key", "a private key"),
    ("*.enc.*", "an encrypted secrets file"),
    ("*.secret.*", "a secrets file"),
    ("secrets.*.yaml", "a secrets file"),
    ("secrets.*.yml", "a secrets file"),
    ("default.secrets.yaml", "a secrets file"),
]

ENV_ALLOWED = ".env.example"


def blocked_reason(path: str) -> str | None:
    """Why editing `path` is blocked, or None when it is allowed."""
    norm = path.replace("\\", "/")
    base = norm.rsplit("/", 1)[-1]
    if "/.git/" in norm or norm.startswith(".git/"):
        return "editing .git internals"
    if base == ".env" or (base.startswith(".env.") and base != ENV_ALLOWED):
        return "editing an .env secrets file"
    for pattern, what in BASENAME_PATTERNS:
        if fnmatch.fnmatchcase(base, pattern):
            return f"editing {what}"
    return None


# Keys holding the new text of an edit or write, across every harness's tool
# schema: Claude Write/Edit/NotebookEdit, Copilot CLI create/edit, Antigravity
# write_to_file/replace_file_content. Lists of dicts (MultiEdit `edits`) are
# searched one level down for the same keys. `old_string` and its aliases are
# never read, so removing an em dash stays allowed.
_NEW_CONTENT_KEYS = (
    "content",
    "new_string",
    "new_source",
    "file_text",
    "new_str",
    "CodeContent",
    "ReplacementContent",
)


def new_content(tool_input: Any) -> list[str]:
    """Every string an edit or write would put into a file, from its tool input."""
    if not isinstance(tool_input, dict):
        return []
    found: list[str] = []
    items = [tool_input]
    for value in tool_input.values():
        if isinstance(value, list):
            items.extend(item for item in value if isinstance(item, dict))
    for item in items:
        for key in _NEW_CONTENT_KEYS:
            value = item.get(key)
            if isinstance(value, str):
                found.append(value)
    for key in PATCH_KEYS:
        text = tool_input.get(key)
        if isinstance(text, str) and "*** Begin Patch" in text:
            found.extend(patch_added_lines(text))
    return found


def protect_files(event: NormalizedEvent) -> Decision:
    """Deny an edit or write that touches a protected path or adds an em dash."""
    if event.event != "pre-tool" or event.tool_kind not in ("edit", "write"):
        return ALLOW
    for path in event.paths:
        if not path:
            continue
        reason = blocked_reason(path)
        if reason is not None:
            return Decision(
                "deny",
                f"BLOCKED by protect-files hook: {reason} ({path}). Use the proper "
                "tool: the project's secret helper for secrets (the workbench-secrets "
                "pack's sops-secret-helper skill when enabled), git for .git, "
                "terraform state commands for tfstate.",
            )
    if any(EM_DASH in text for text in new_content(event.raw.get("tool_input"))):
        target = f" ({', '.join(event.paths)})" if event.paths else ""
        return Decision(
            "deny",
            f"BLOCKED by protect-files hook: the new content{target} contains an em dash "
            "(U+2014). Use a plain hyphen (-) instead and retry the edit.",
        )
    return ALLOW


# --- dispatch -----------------------------------------------------------------

HOOKS: dict[str, Callable[[NormalizedEvent], Decision]] = {
    "guard-bash": guard_bash,
    "protect-files": protect_files,
}


def decide(hook: str, event: NormalizedEvent) -> Decision:
    """Run the named hook's logic over a normalized event."""
    try:
        handler = HOOKS[hook]
    except KeyError:
        raise ValueError(f"unknown hook {hook!r}; expected one of {sorted(HOOKS)}") from None
    return handler(event)
