"""Tests for the PreToolUse bash guardrail.

This hook is the only thing between an agent and an irreversible command, and it
had no tests until a session used a file-scoped restore to destroy its own
uncommitted work while the guard stayed silent.
"""

import json
import os
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.core import KUBECTL_SECRET_READ_REASON, NormalizedEvent  # noqa: E402
from lib.core import decide as core_decide  # noqa: E402

HOOK = Path(__file__).resolve().parents[1] / "guard-bash.py"


def decide(command: str):
    """Run the hook exactly as Claude Code does. Returns the deny reason, or None."""
    proc = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"tool_input": {"command": command}}),
        capture_output=True,
        text=True,
    )
    if not proc.stdout.strip():
        return None
    hso = json.loads(proc.stdout).get("hookSpecificOutput", {})
    if hso.get("permissionDecision") != "deny":
        return None
    return hso.get("permissionDecisionReason", "")


ALLOWED = [
    "git status",
    "git diff HEAD",
    "git log --oneline -5",
    "git commit -m 'x'",
    "git push",
    "git push --force-with-lease",
    "terraform plan -out=tfplan",
    "terraform apply tfplan",
    "helm template ./chart",
    "helmfile diff",
    "kubectl get pods",
    "kubectl delete pod my-pod",
    "rm -rf ./build",
    "mise run test",
    "git stash list",
    "git stash apply stash@{0}",
    "git checkout -b feature",
    "git checkout main",
]

BLOCKED = [
    "terraform destroy",
    "terraform apply",
    "terraform state rm aws_instance.x",
    "helm uninstall release",
    "helmfile destroy",
    "kubectl delete namespace prod",
    "git push --force",
    "git reset --hard origin/main",
    "git stash pop",
    "git stash drop",
    "sops -d secrets.yaml",
]

DISCARDS_UNCOMMITTED_WORK = [
    "git checkout -- .",
    "git checkout -- src/main.py",
    "git checkout HEAD -- src/main.py",
    "git restore src/main.py",
    "git restore .",
    "git restore --staged --worktree src/main.py",
    "git clean -fd",
    "git clean -xfd",
]


SECRET_VALUE_READS = [
    "kubectl get secret foo -o yaml",
    "kubectl -n ns get secrets -ojson",
    "kubectl get secret/foo --output=jsonpath='{.data}'",
    "kubectl get secret foo -o=go-template-file=t.tpl",
    "kubectl get secret foo -o jsonpath-as-json='{.data}'",
    "kubectl describe secret foo",
    "kubectl describe secrets -n ns",
    "kubectl describe secret.v1 x",
    "kubectl get secret x --template={{.data}}",
    "kubectl get secret x --template '{{.data}}'",
    "mise exec -- kubectl get secret foo -o yaml",
    "echo hi && kubectl get secret foo -o json | base64 -d",
    "kubectl get -o yaml secret x",
    "kubectl get cm,secret -o yaml",
    "kubectl get secret,cm -o json",
    "kubectl get secret x -o 'jsonpath={.data}'",
    'kubectl get secret x -o "yaml"',
    'kubectl get secret x --output="json"',
    "kubectl get secret x -o template='{{.data}}'",
    "kubectl get secret x -o template-file=t.tpl",
    "kubectl get secret x -o go-template='{{.data}}'",
    "kubectl get secret x -o jsonpath-file=p.txt",
    "kubectl get secret.v1 x -o yaml",
    "kubectl get secrets.v1. -o yaml",
    "/usr/bin/kubectl get secret x -o yaml",
    "kubectl get pods; kubectl get secret x -o yaml",
    "kubectl get secret x -o custom-columns=A:.data",
    "kubectl get secrets -o custom-columns=A:.stringData.password",
]

SECRET_NAME_LISTS = [
    "kubectl get secrets",
    "kubectl get secrets -o name",
    "kubectl get secret -n ns -o custom-columns=NAME:.metadata.name",
    "kubectl get pods -o yaml",
    "kubectl describe pod secret-reader",
    "kubectl describe pods -l secret=1",
    "kubectl describe pod x -n secret",
    "kubectl get secret x -o name",
    "kubectl get secrets -o custom-columns=NAME:.metadata.name",
    "kubectl get pods --namespace secret -o yaml",
    "kubectl get pods --context secret -o yaml",
    "kubectl get pod secret -o yaml",
    "kubectl get secretstores -o yaml",
    "kubectl get externalsecrets -o yaml",
]


@pytest.mark.parametrize("cmd", SECRET_VALUE_READS)
def test_secret_value_reads_denied(cmd):
    event = NormalizedEvent(event="pre-tool", tool_kind="shell", command=cmd)
    decision = core_decide("guard-bash", event)
    assert decision.action == "deny"
    assert decision.reason.endswith(f" - {KUBECTL_SECRET_READ_REASON}")


@pytest.mark.parametrize("cmd", SECRET_NAME_LISTS)
def test_secret_name_lists_allowed(cmd):
    assert decide(cmd) is None


@pytest.mark.parametrize("cmd", ALLOWED)
def test_ordinary_commands_are_allowed(cmd):
    assert decide(cmd) is None, f"guard wrongly blocked: {cmd}"


@pytest.mark.parametrize("cmd", BLOCKED)
def test_destructive_commands_are_blocked(cmd):
    assert decide(cmd) is not None, f"guard failed to block: {cmd}"


@pytest.mark.parametrize("cmd", DISCARDS_UNCOMMITTED_WORK)
def test_commands_that_discard_uncommitted_work_are_blocked(cmd):
    """A file-scoped restore is exactly as destructive as a whole-tree one."""
    reason = decide(cmd)
    assert reason is not None, f"guard failed to block: {cmd}"
    assert "uncommitted" in reason.lower() or "discard" in reason.lower()


def test_the_guard_survives_compound_commands():
    assert decide("mise run test && " + DISCARDS_UNCOMMITTED_WORK[1]) is not None
    assert decide("echo hi; " + BLOCKED[0]) is not None
    assert decide("echo hi && git status") is None


def test_wrapper_prefixes_do_not_smuggle_a_blocked_command():
    for prefix in ("sudo ", "env FOO=1 ", "nohup "):
        cmd = prefix + BLOCKED[0]
        assert decide(cmd) is not None, f"guard bypassed via prefix: {cmd}"


def test_malformed_input_fails_closed():
    proc = subprocess.run(
        [sys.executable, str(HOOK)], input="not json", capture_output=True, text=True
    )
    assert proc.returncode == 2
    assert proc.stderr.strip()


# --- idle no-op / polling heartbeats ------------------------------------
#
# Written from a peer-session token review: 2,108 Bash calls in one session
# were bare `true` / `echo waiting` / `sleep 1` used to poll or wait out a
# background task, at 504M cache-read tokens. The fix is to deny the no-op
# and point the agent at run_in_background / Monitor / a bounded until-loop.

IDLE_NOOP_BLOCKED = [
    "true",
    ":",
    "sleep 1",
    "sleep 30",
    "sleep 2.5",
    "echo waiting",
    "echo 'waiting...'",
    "echo idle",
    "echo ...",
    "sleep 5 && true",
    "true && sleep 5",
    "echo waiting; sleep 10",
    "sleep 5 && sleep 5 && sleep 5",
    ": ; sleep 1",
]

IDLE_NOOP_ALLOWED = [
    # sleep inside a bounded until/while loop that checks a condition
    "until curl -sf http://localhost:8080/health; do sleep 2; done",
    "while ! kubectl get pod my-pod | grep Running; do sleep 5; done",
    # echo feeding a pipe or redirect is not a heartbeat
    "echo waiting | tee /tmp/status.log",
    "echo waiting > /tmp/status.log",
    # cmd || true is a fallback, not an idle wait
    "mise run test || true",
    "rm -f stale.lock || true",
    # true/sleep chained with real work is not idle
    "sleep 5 && pytest",
    "true && mise run lint",
    # true embedded in real script logic, not a bare no-op call
    "if ! grep -q ready status.txt; then true; fi",
    # ordinary echo unrelated to waiting
    "echo 'build finished'",
]


@pytest.mark.parametrize("cmd", IDLE_NOOP_BLOCKED)
def test_idle_noop_commands_are_blocked(cmd):
    reason = decide(cmd)
    assert reason is not None, f"guard failed to block idle no-op: {cmd}"
    assert "run_in_background" in reason or "Monitor" in reason or "until-loop" in reason


@pytest.mark.parametrize("cmd", IDLE_NOOP_ALLOWED)
def test_legitimate_commands_are_not_blocked_as_idle_noop(cmd):
    assert decide(cmd) is None, f"guard wrongly blocked as idle no-op: {cmd}"


_STORAGE = "ce" + "ph"


def test_storage_osd_rule_removed():
    assert decide(_STORAGE + " osd purge 3") is None


def test_hook_text_is_generic():
    text = HOOK.read_text()
    assert "~/." + "claude" not in text
    assert (_STORAGE.upper() + "_DISK_SWAP_RUNBOOK") not in text
    assert "rules/terraform.md" in text and "rules/sops.md" in text


def test_sops_decrypt_denied_generic_message():
    reason = decide("sops -d secrets.yaml")
    assert reason and "transcript" in reason and "workbench-secrets" in reason


# --- em dash commit guard ---------------------------------------------------

DASH = "\u2014"


def decide_in(command: str, cwd: Path):
    """Like decide, with an event cwd. Returns the deny reason, or None."""
    proc = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"tool_input": {"command": command}, "cwd": str(cwd)}),
        capture_output=True,
        text=True,
    )
    if not proc.stdout.strip():
        return None
    hso = json.loads(proc.stdout).get("hookSpecificOutput", {})
    return hso.get("permissionDecisionReason") if hso.get("permissionDecision") == "deny" else None


@pytest.mark.parametrize(
    "command",
    [
        f'git commit -m "fix {DASH} thing"',
        f'git -C repo commit -m "fix {DASH} thing"',
    ],
)
def test_commit_message_em_dash_denied(command):
    reason = decide(command)
    assert reason is not None
    assert "U+2014" in reason
    assert "hyphen" in reason


@pytest.mark.parametrize(
    "command",
    [
        f"git commit -F - <<'EOF'\nfix {DASH} thing\nEOF",
        f"git commit -m \"$(cat <<'EOF'\nfix {DASH} thing\n\nbody\nEOF\n)\"",
    ],
)
def test_commit_heredoc_em_dash_denied(command):
    reason = decide(command)
    assert reason is not None
    assert "U+2014" in reason


@pytest.mark.parametrize("flag", ["-F msg.txt", "-Fmsg.txt", "--file msg.txt", "--file=msg.txt"])
def test_commit_message_file_em_dash(flag, tmp_path):
    command = f"git commit {flag}"
    (tmp_path / "msg.txt").write_text(f"fix {DASH} thing\n", encoding="utf-8")
    assert "U+2014" in (decide_in(command, tmp_path) or "")
    (tmp_path / "msg.txt").write_text("fix - thing\n", encoding="utf-8")
    assert decide_in(command, tmp_path) is None
    (tmp_path / "msg.txt").unlink()
    assert decide_in(command, tmp_path) is None


def test_commit_without_em_dash_allowed():
    assert decide('git commit -m "fix - thing"') is None
    assert decide(f'echo "{DASH}"') is None
    assert decide(f'git log --grep "{DASH}"') is None


CMD = "kubectl delete ns argo-workflows"
FAKE_TOKEN = "CANARY-token-123"


def _item(subject=CMD, choice=0, via="web", age=timedelta(hours=1), status="answered"):
    when = datetime.now(timezone.utc) - age
    return {
        "id": "apr-1",
        "subject": subject,
        "status": status,
        "answer": {"choice": choice, "label": "Go" if choice == 0 else "No-go"},
        "answered_at": when.isoformat(),
        "answered_via": via,
    }


@pytest.fixture
def approvals_server():
    seen = {}
    body = {"items": []}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen["path"] = self.path
            seen["auth"] = self.headers.get("Authorization")
            seen["session"] = self.headers.get("X-Orch-Session")
            if body.get("redirect") and not self.path.startswith("/moved"):
                self.send_response(302)
                self.send_header("Location", "/moved")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            payload = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", body, seen
    server.shutdown()


def _run(command, env):
    base = {k: v for k, v in os.environ.items() if not k.startswith("ORCH_")}
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"tool_input": {"command": command}}),
        capture_output=True,
        text=True,
        env={**base, **env},
    )


@pytest.mark.parametrize(
    ("command", "item", "allowed"),
    [
        (CMD, _item(), True),
        (CMD, _item(choice=1), False),
        (f"{CMD} && echo hi", _item(), False),
        ("kubectl delete ns other", _item(), False),
        (CMD, _item(via="chat"), False),
        (CMD, _item(age=timedelta(hours=25)), False),
    ],
)
def test_cluster_delete_honours_exact_go_approval(approvals_server, command, item, allowed):
    url, body, seen = approvals_server
    body["items"] = [item]
    proc = _run(
        command,
        {"ORCH_AGENT_URL": url, "ORCH_AGENT_TOKEN": FAKE_TOKEN, "ORCH_SESSION_ID": "s1"},
    )
    assert proc.returncode == 0
    assert ("allowed by approval apr-1" in proc.stderr) is allowed
    assert ("permissionDecision" in proc.stdout) is (not allowed)
    assert seen["auth"] == f"Bearer {FAKE_TOKEN}"
    assert seen["session"] == "s1"
    assert FAKE_TOKEN not in proc.stdout + proc.stderr


def test_cluster_delete_approval_fetch_follows_no_redirect(approvals_server):
    url, body, seen = approvals_server
    body.update(items=[_item()], redirect=True)
    proc = _run(
        CMD,
        {"ORCH_AGENT_URL": url, "ORCH_AGENT_TOKEN": FAKE_TOKEN, "ORCH_SESSION_ID": "s1"},
    )
    assert proc.returncode == 0
    assert "permissionDecision" in proc.stdout
    assert seen["path"] != "/moved"


@pytest.mark.parametrize(
    "env",
    [
        {},
        {
            "ORCH_AGENT_URL": "http://127.0.0.1:9",
            "ORCH_AGENT_TOKEN": FAKE_TOKEN,
            "ORCH_SESSION_ID": "s1",
        },
        {"ORCH_AGENT_URL": "http://127.0.0.1:9", "ORCH_AGENT_TOKEN": FAKE_TOKEN},
    ],
)
def test_cluster_delete_denied_without_reachable_approvals(env):
    proc = _run(CMD, env)
    assert "permissionDecision" in proc.stdout
    assert FAKE_TOKEN not in proc.stdout + proc.stderr


def test_cluster_delete_denial_names_approval_and_restart():
    reason = decide(CMD)
    assert "orchestrator_approval_ask" in reason
    assert "restart" in reason


# --- executed text only: heredoc bodies and quoted data are not commands -----

MENTION_ALLOWED = [
    "cat > r.md <<'EOF'\nkubectl delete ns argo\nEOF",
    "cat > r.md <<EOF\nhelm uninstall argo\nterraform destroy\nEOF",
    "cat > r.md <<-'EOF'\n\tkubectl delete ns argo; helm uninstall x\n\tEOF",
    "cat > r.md <<'EOF'\nRun `kubectl delete ns argo` after approval.\nEOF\nls r.md",
    "tee notes.md <<'EOF'\nterraform destroy\nEOF",
    "git commit -F - <<'EOF'\nfix: guard kubectl delete ns argo\nEOF",
    'echo "note; kubectl delete ns argo"',
    "echo 'run `kubectl delete ns argo` later'",
    "printf '%s\\n' \"a\nhelm uninstall x\"",
    "echo 'done && terraform destroy' | tee -a notes.md",
    "cat 'x | kubectl delete ns argo'",
    "cat > report.md <<'EOF'\nThen kubectl delete ns argo.\nEOF",
    "tee notes.md <<'EOF'\nkubectl delete ns argo\nEOF",
    "gh pr create --body \"$(cat <<'EOF'\n## Summary\nRuns kubectl delete ns argo.\nEOF\n)\"",
    "git commit -m \"$(cat <<'EOF'\nfix: stop helm uninstall x\nEOF\n)\"",
    "cd docs && cat > r.md <<'EOF'\nkubectl delete ns argo\nEOF",
    "mkdir -p docs/a docs/b && cat > docs/a/r.md <<'EOF'\nhelm uninstall x\nEOF",
    "cd docs && mkdir -p plans && tee plans/r.md <<'EOF'\nterraform destroy\nEOF",
    "cat > 'docs/x.md' <<'EOF'\nkubectl delete ns argo\nEOF",
    "tee 'notes.md' <<'EOF'\nkubectl delete ns argo\nEOF",
    "echo 'kubectl delete ns argo' | tee -a 'notes.md'",
    "printf '%s\\n' 'kubectl delete ns argo' > 'notes.md'",
]

REAL_DELETE_DENIED = [
    "kubectl delete ns argo",
    "foo && kubectl delete ns argo",
    "bash -c 'kubectl delete ns argo'",
    "eval 'kubectl delete ns argo'",
    "kubectl exec -i p -- sh <<EOF\nkubectl delete ns argo\nEOF",
    'echo "$(kubectl delete ns argo)"',
    "echo $(kubectl delete ns argo)",
    'echo "`kubectl delete ns argo`"',
    "kubectl delete ns argo <<EOF\nx\nEOF",
    "cat <<'EOF'\nnote\nEOF\nkubectl delete ns argo",
    "cat <<EOF\n$(kubectl delete ns argo)\nEOF",
    "bash <<'EOF'\nkubectl delete ns argo\nEOF",
    "cat <<'EOF' | sh\nhelm uninstall x\nEOF",
    "echo hi <<X\nkubectl delete ns argo",
    'echo "<<X"\nkubectl delete ns argo\nX',
    "# don't\nkubectl delete ns argo",
    "echo 'it' && terraform destroy",
    "bash -c \"$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n)\"",
    "sh -c \"$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n)\"",
    "eval \"$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n)\"",
    'eval "$(cat <<EOF\nkubectl delete ns argo\nEOF\n)"',
    "bash -c \"$(cat <<'EOF'\nterraform destroy\nEOF\n)\"",
    "x=$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n); $x",
    "x=$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n); eval \"$x\"",
    "source /dev/stdin <<'EOF'\nkubectl delete ns argo\nEOF",
    ". /dev/stdin <<'EOF'\nkubectl delete ns argo\nEOF",
    "(cat <<'EOF'\nkubectl delete ns argo\nEOF\n) | bash",
    "{ cat <<'EOF'\nkubectl delete ns argo\nEOF\n} | bash",
    "cat <<'EOF' | ash\nkubectl delete ns argo\nEOF",
    "cat <<'EOF' | fish\nkubectl delete ns argo\nEOF",
    "tee >(bash) <<'EOF'\nkubectl delete ns argo\nEOF",
    "if true; then\ncat <<'EOF'\nkubectl delete ns argo\nEOF\nfi | bash",
    'eval echo "x; kubectl delete ns argo"',
    "eval echo '$(kubectl delete ns argo)'",
    'echo "x; kubectl delete ns argo" | bash',
    "echo '$(kubectl delete ns argo)' | sh",
    'echo "x; kubectl delete ns argo" | tee /dev/null | bash',
    'ssh host "x; kubectl delete ns argo"',
    "printf -v c 'x; kubectl delete ns argo'; eval \"$c\"",
    "cat <<E'O'F\nx\nEOF\nkubectl delete ns argo\nE",
    'cat <<E"OF"\nx\nEOF\nkubectl delete ns argo\nE',
    "cat <<E\\OF\nx\nEOF\nkubectl delete ns argo\nE",
    "cat <<A$B\nx\nA$B\nkubectl delete ns argo\nA",
    "cat <<A${B}\nx\nA${B}\nkubectl delete ns argo\nA",
    "cat > r.md <<E'O'F\nx\nEOF\nkubectl delete ns argo\nE",
    "gh pr create --dry-run --body \"$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n)\" | bash",
    "git commit -m \"$(cat <<'EOF'\nkubectl delete ns argo\nEOF\n)\" | sh",
    "tee x.sh <<'EOF' && sh x.sh\nkubectl delete ns argo\nEOF",
    "cat <<'EOF' >x; bash x\nkubectl delete ns argo\nEOF",
    "cat <<'EOF' >x & bash x\nkubectl delete ns argo\nEOF",
    "cat <<EOF-x\nx\nEOF-x\nkubectl delete ns argo\nEOF",
    "cat <<'EOF'.x\nx\nEOF.x\nkubectl delete ns argo\nEOF",
    "cat <<EOF:\nx\nEOF:\nkubectl delete ns argo\nEOF",
    "cat <<EOF\r\nx\nEOF\r\nkubectl delete ns argo\nEOF",
    "cat <<'EOF'\r\nx\nEOF\r\nkubectl delete ns argo\nEOF",
    "cat <<EOF \\\n; kubectl delete ns argo\nx\nEOF",
    "cat() { bash; }; cat <<'EOF'\nkubectl delete ns argo\nEOF",
    "cat() { bash; }\ncat <<'EOF'\nkubectl delete ns argo\nEOF",
    "trap 'bash /tmp/x.sh' EXIT; cat <<'EOF' > /tmp/x.sh\nkubectl delete ns argo\nEOF",
    "coproc bash; cat <<'EOF' >&${COPROC[1]}\nkubectl delete ns argo\nEOF",
    "mkfifo f; (bash f &); cat <<'EOF' > f\nkubectl delete ns argo\nEOF",
    "cat <<EOF\nEO\\\nF\nkubectl delete ns argo\nEOF",
    "printf -v 'a[$(kubectl delete ns argo)]' x",
    "printf -v 'a[`kubectl delete ns argo`]' x",
    "printf -v a x; kubectl delete ns argo",
    'git commit -m "$(cat <<\'EOF\'\nx\nEOF)"\nkubectl delete ns argo\nEOF\n)"',
    'gh pr create --body "$(cat <<\'EOF\'\nx\nEOF)"\nkubectl delete ns argo\nEOF\n)"',
    "cat > r.md <<'EOF'\nx\nEOF)\nkubectl delete ns argo\nEOF",
    "cat > r.md <<-'EOF'\nx\n\tEOF;\nkubectl delete ns argo\n\tEOF",
    "cd x && kubectl delete ns argo <<EOF\nx\nEOF",
    "cd $(kubectl delete ns argo) && cat <<'EOF' > f\nx\nEOF",
    "mkdir -p x; kubectl delete ns argo",
    "mkdir -p x && kubectl delete ns argo",
    "cat > '$(kubectl delete ns argo)' <<'EOF'\nx\nEOF\nkubectl delete ns argo",
]


@pytest.mark.parametrize("cmd", MENTION_ALLOWED)
def test_mention_in_heredoc_or_quoted_text_is_allowed(cmd):
    assert decide(cmd) is None, f"guard wrongly blocked a mention: {cmd!r}"


@pytest.mark.parametrize("cmd", REAL_DELETE_DENIED)
def test_executed_destructive_command_is_still_denied(cmd):
    assert decide(cmd) is not None, f"guard failed to block: {cmd!r}"


def test_quoted_separator_in_echo_is_not_an_idle_noop():
    assert decide("echo 'waiting; true'") is None
