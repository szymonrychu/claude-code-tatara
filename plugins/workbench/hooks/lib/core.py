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
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, NamedTuple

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

# Split a compound command into the individual commands it will run (see _raw_segments).
SEPARATORS = re.compile(r"(?:\|\||&&|;|\||\n)")
_DQ = r'"(?:[^"\\]|\\.)*"'
# A quoted string or an escaped character.
_QUOTED_TEXT = re.compile(rf"'[^']*'|{_DQ}|\\.", re.S)

# (pattern, reason). Patterns are matched against each stripped segment.
KUBECTL_BULK_REASON = (
    "Bulk / cluster-scoped kubectl delete is blocked. Delete a single "
    "named namespaced resource, or run this one yourself. An exact-command Go "
    "approval allows it: file orchestrator_approval_ask whose subject is this exact "
    "single command line (no pipes, no &&), then rerun it. After a plugin upgrade, "
    "restart the session (handoff) before the new guard loads."
)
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
]

COMPILED = [(re.compile(p), r) for p, r in RULES]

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


class _Split(NamedTuple):
    parts: list[str]
    seps: list[str]  # seps[k] is the separator after parts[k]
    quote: str  # the quote left open at the end, "" when balanced

    def part_at(self, pos: int) -> tuple[int, int]:
        """(index, offset) of the part holding character pos."""
        offset = 0
        for k, sep in enumerate(self.seps):
            if offset + len(self.parts[k]) >= pos:
                return k, offset
            offset += len(self.parts[k]) + len(sep)
        return len(self.seps), offset


def _split(cmd: str) -> _Split:
    """Split on SEPARATORS outside quotes."""
    parts: list[str] = []
    seps: list[str] = []
    start, quote, i = 0, "", 0
    while i < len(cmd):
        c = cmd[i]
        if quote == "'":
            quote = "" if c == "'" else quote
        elif c == "\\":
            i += 1
        elif quote:
            quote = "" if c == '"' else quote
        elif c in "'\"":
            quote = c
        elif m := SEPARATORS.match(cmd, i):
            parts.append(cmd[start:i])
            seps.append(m.group())
            i = start = m.end()
            continue
        i += 1
    return _Split([*parts, cmd[start:]], seps, quote)


# Commands that only print or record their arguments and never run them.
_RECORDERS = re.compile(
    r"(?:echo|printf(?!.*\s-v\b)|cat|tee|git\s+(?:commit|tag)"
    r"|gh\s+(?:pr|issue|release)|glab\s+(?:mr|issue|release))(?:\s|$)",
    re.S,
)
# Pipe consumers that never run their input.
_PIPE_SINKS = re.compile(r"(?:cat|tee|grep|head|tail|wc|sort)(?:\s|$)")


def _recorder(split: _Split, k: int) -> bool:
    """True when parts[k] is a recorder and every pipe after it ends in a sink."""
    if not _RECORDERS.match(split.parts[k].strip()):
        return False
    while k < len(split.seps) and split.seps[k] == "|":
        k += 1
        if not _PIPE_SINKS.match(split.parts[k].strip()):
            return False
    return True


def segments(cmd: str):
    for _, seg, _ in _raw_segments(cmd):
        yield seg


def _drop_prefixes(seg: str) -> str:
    """Strip env assignments and prefixes so `FOO=1 sudo terraform destroy` matches `terraform`."""
    while seg:
        head = seg.split(None, 1)
        if len(head) == 2 and (
            re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", head[0])
            or head[0] in ("sudo", "command", "nohup", "time", "env", "eval")
        ):
            seg = head[1].strip()
        else:
            break
    return seg


def _raw_segments(cmd: str):
    """Yield (raw, seg, recorder): each command as written, with its prefixes dropped.

    Separators inside quotes split only where they cannot run: in the arguments of a
    recorder whose output reaches no executor. Elsewhere the split is naive, since
    over-splitting is the safe direction.
    """
    text = _COMMENT.sub(lambda m: m.group(1) or "", cmd)
    split = _split(text)
    whole = not split.quote and ">(" not in text
    for k, part in enumerate(split.parts):
        recorder = whole and _recorder(split, k)
        for raw in [part] if recorder else SEPARATORS.split(part):
            if seg := _drop_prefixes(raw.strip()):
                yield raw, seg, recorder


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
_QUOTED = rf"({_DQ}|'[^']*')"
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


# cat, echo, printf and tee only print their arguments: a single-quoted one never runs.
_DATA_SINKS = {"cat", "echo", "printf", "tee"}
_SINGLE_QUOTED_ARG = re.compile(rf"""(\\.|{_DQ})|'[^']*'""", re.S)
_COMPOUND = re.compile(r"(?<![\w-])(?:do|then|else|elif)(?![\w-])")
# `$(cat <<EOF ... EOF)` as one argument; the terminator line is checked in _message_heredocs.
_SUBST_HEREDOC = re.compile(
    r"\$\(\s*cat\s+<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2[ \t]*\n(.*?)\n(\t*)\3\n\s*\)",
    re.S,
)
# Commands whose `$(cat <<EOF)` argument is a message: a PR, MR or commit body.
_MESSAGE_COMMAND = re.compile(
    r"(?:git\s+(?:commit|tag)|gh\s+(?:pr|issue|release)|glab\s+(?:mr|issue|release))\s"
)


def _top_level(prefix: str) -> bool:
    """True when prefix leaves no quote, group, substitution, block or continuation open."""
    text = _COMMENT.sub(lambda m: m.group(1) or "", prefix)
    if _split(text).quote or text.rstrip(" \t").endswith("\\"):
        return False
    bare = _QUOTED_TEXT.sub("", text)
    return (
        bare.count("(") == bare.count(")")
        and bare.count("{") == bare.count("}")
        and "`" not in bare
        and not _COMPOUND.search(bare)
    )


def _unpiped_recorder(split: _Split, k: int) -> bool:
    """True when parts[k] is a recorder whose output is not piped onward."""
    return _recorder(split, k) and (k == len(split.seps) or split.seps[k] != "|")


# `2>&1`, `>&2`, `<&0`, `&>f`: redirections, not command separators.
_AMP_REDIRECT = re.compile(r"\d*[<>]&-?\d*|&>>?")


def _ends_line(rest: str) -> bool:
    """True when no other command follows on the opener line after the heredoc."""
    bare = _AMP_REDIRECT.sub("", _QUOTED_TEXT.sub("", rest))
    return not any(c in bare for c in ";&|")


def _is_data_heredoc(before: str, line: str, start: int) -> bool:
    """True when the heredoc at line[start] feeds a top-level recorder not piped onward,
    and is the last command on its opener line."""
    split = _split(line)
    k, offset = split.part_at(start)
    return (
        _top_level(before + "\n" + line[:offset])
        and _unpiped_recorder(split, k)
        and _ends_line(line[start:])
    )


def _odd_delimiter(cmd: str) -> bool:
    """True when a heredoc delimiter is not a plain or fully quoted word (`E'O'F`, `A$B`):
    the regex would end its body at the wrong line."""
    return any(re.match(r"[\w'\"\\$]", cmd[m.end() :]) for m in _HEREDOC.finditer(cmd))


def _message_heredocs(cmd: str) -> tuple[str, list[Heredoc]]:
    """Replace each `$(cat <<EOF ... EOF)` message argument of git, gh and glab with a word."""
    found = list(_SUBST_HEREDOC.finditer(cmd))
    marks = iter(range(len(found)))
    marked = _SUBST_HEREDOC.sub(lambda _: f"__heredoc{next(marks)}__", cmd)
    split = _split(marked)
    text, bodies = marked, []
    for n, m in enumerate(found):
        mark = f"__heredoc{n}__"
        k, offset = split.part_at(marked.index(mark))
        message = (
            not (m.group(5) and not m.group(1))
            and _MESSAGE_COMMAND.match(split.parts[k].strip())
            and _unpiped_recorder(split, k)
            and _top_level(marked[:offset])
        )
        text = text.replace(mark, "MESSAGE" if message else m.group(0))
        if message:
            bodies.append(Heredoc(m.group(4), bool(m.group(2))))
    return text, bodies


def guard_segments(cmd: str, depth: int = 0):
    """Yield (original, normalized) segments of the executed text.

    At the top level a heredoc body is dropped only when it is provably data: fed to a
    top-level recorder (cat, tee, git commit, gh pr) whose output is not piped on, or a
    `$(cat <<EOF)` message argument of git, gh or glab, never piped onward. A data
    heredoc must also end its opener line, and any odd delimiter (`E'O'F`, `A$B`)
    keeps every body in the command as text. An unquoted dropped body still runs its
    substitutions. Every other body stays command text. Recurses into wrappers and
    substitutions.
    """
    if depth > _MAX_DEPTH:
        return
    text, bodies = cmd, []
    if not depth and ">(" not in cmd and not _odd_delimiter(cmd):
        text, bodies = _message_heredocs(cmd)
        text, data = _heredocs(text, _is_data_heredoc)
        bodies += data
    for body in bodies:
        for inner in [] if body.quoted else _substitutions(body.text):
            yield from guard_segments(inner, depth + 1)
    for raw, seg, recorder in _raw_segments(text):
        scan = raw
        if recorder and raw.split(None, 1)[0] in _DATA_SINKS:
            scan = _SINGLE_QUOTED_ARG.sub(lambda m: m.group(1) or "", raw)
        for inner in (*_wrapped(scan), *_substitutions(scan)):
            yield from guard_segments(inner, depth + 1)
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
_COMMENT = re.compile(rf"({_QUOTED_TEXT.pattern})|(?<![^\s();<>|&])#[^\n]*", re.S)


class Heredoc(NamedTuple):
    text: str
    quoted: bool  # a quoted delimiter: the body runs no substitutions


def _terminator(lines: list[str], i: int, m: re.Match[str]) -> int | None:
    word, tabs = m.group(3), bool(m.group(1))
    return next(
        (j for j in range(i, len(lines)) if (lines[j].lstrip("\t") if tabs else lines[j]) == word),
        None,
    )


def _heredocs(
    command: str, is_data: Callable[[str, str, int], bool] = lambda *_: True
) -> tuple[str, list[Heredoc]]:
    """Split heredoc bodies out of command: (text without them, the dropped bodies).

    A body is dropped when is_data(text before the opener line, opener line, offset of
    `<<`) holds, else kept as text. A `<<` inside quotes is not a heredoc, and an
    unterminated one keeps its lines.
    """
    lines = command.split("\n")
    kept: list[str] = []
    bodies: list[Heredoc] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for m in _HEREDOC.finditer(line):
            if _split(line[: m.start()]).quote:
                continue
            end = _terminator(lines, i, m)
            if end is None:
                break
            if is_data("\n".join(kept[:-1]), line, m.start()):
                bodies.append(Heredoc("\n".join(lines[i:end]), bool(m.group(2))))
            else:
                kept.extend(lines[i : end + 1])
            i = end + 1
    return "\n".join(kept), bodies


def _tokens(command: str) -> list[str]:
    """Shell-ish tokens: words with quotes removed, operators (newline included) as tokens."""
    text = _COMMENT.sub(lambda m: m.group(1) or "", _heredocs(command)[0])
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
