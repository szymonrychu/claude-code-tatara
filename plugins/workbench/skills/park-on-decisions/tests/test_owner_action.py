import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

import owner_action  # noqa: E402

CMD = "terraform -chdir=code/terraform/gitlab apply"


class Fake:
    def __init__(self):
        self.task = {"key": "T-7", "version": 3, "labels": ["dreaming"]}
        self.requests = []
        self.approvals = {}
        self.bump_once = False
        self.approval_status = None
        self.approval_body = None


@pytest.fixture
def fake():
    state = Fake()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, obj):
            raw = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n)) if n else None

        def _rec(self, body=None):
            state.requests.append(
                {
                    "method": self.command,
                    "path": self.path,
                    "auth": self.headers.get("Authorization"),
                    "session": self.headers.get("X-Orch-Session"),
                    "body": body,
                }
            )

        def do_GET(self):
            self._rec()
            self._send(200, state.task)

        def do_PATCH(self):
            body = self._body()
            self._rec(body)
            if state.bump_once:
                state.bump_once = False
                state.task["version"] += 1
            if body["version"] != state.task["version"]:
                return self._send(412, {"error": {"code": "version_conflict"}})
            state.task["labels"] = body["labels"]
            state.task["version"] += 1
            self._send(200, state.task)

        def do_POST(self):
            body = self._body()
            self._rec(body)
            if state.approval_status:
                return self._send(state.approval_status, state.approval_body)
            key = body["client_key"]
            if key in state.approvals:
                return self._send(200, state.approvals[key])
            state.approvals[key] = {"id": 41, "url": "http://x/approvals/41"}
            self._send(201, state.approvals[key])

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    state.url = f"http://127.0.0.1:{srv.server_address[1]}"
    yield state
    srv.shutdown()
    srv.server_close()


def run_mark(fake):
    return owner_action.mark(fake.url, "tok", "sid", "T-7", CMD, "run apply")


def test_mark_adds_label_and_files_approval(fake):
    out = run_mark(fake)
    assert fake.task["labels"] == ["dreaming", "blocked:owner-action"]
    post = [r for r in fake.requests if r["method"] == "POST"][0]
    assert post["path"] == "/agent/v1/tasks/T-7/approvals"
    assert post["body"]["subject"] == CMD
    assert post["body"]["client_key"] == owner_action.client_key(CMD)
    for r in fake.requests:
        assert r["auth"] == "Bearer tok"
        assert r["session"] == "sid"
    assert out["approval_id"] == 41
    assert out["label"] == "blocked:owner-action"


def test_mark_is_idempotent(fake):
    first = run_mark(fake)
    fake.requests.clear()
    second = run_mark(fake)
    assert not [r for r in fake.requests if r["method"] == "PATCH"]
    assert second["approval_id"] == first["approval_id"]
    assert fake.task["labels"].count("blocked:owner-action") == 1


def test_mark_retries_once_on_stale_version(fake):
    fake.bump_once = True
    run_mark(fake)
    methods = [r["method"] for r in fake.requests]
    assert methods == ["GET", "PATCH", "GET", "PATCH", "POST"]
    assert "blocked:owner-action" in fake.task["labels"]


def _env(monkeypatch, fake):
    monkeypatch.setenv("ORCH_AGENT_URL", fake.url)
    monkeypatch.setenv("ORCH_AGENT_TOKEN", "tok")
    monkeypatch.setenv("ORCH_SESSION_ID", "sid")


def _argv(command=CMD):
    return ["mark", "--task", "T-7", "--command", command, "--title", "t"]


def test_cli_refuses_multiline_command(fake, monkeypatch):
    _env(monkeypatch, fake)
    assert owner_action.main(_argv("a\nb")) == 2
    assert fake.requests == []


def test_cli_without_env_exits_2(fake, monkeypatch):
    for k in ("ORCH_AGENT_URL", "ORCH_AGENT_TOKEN", "ORCH_SESSION_ID"):
        monkeypatch.delenv(k, raising=False)
    assert owner_action.main(_argv()) == 2
    assert fake.requests == []


def test_cli_ask_in_chat_exits_3(fake, monkeypatch, capsys):
    _env(monkeypatch, fake)
    fake.approval_status = 409
    fake.approval_body = {"error": {"code": "ask_in_chat", "message": "ask in chat"}}
    assert owner_action.main(_argv()) == 3
    assert "ask_in_chat" in capsys.readouterr().err


def test_cli_prints_one_json_line(fake, monkeypatch, capsys):
    _env(monkeypatch, fake)
    assert owner_action.main(_argv()) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["task"] == "T-7" and out["approval_id"] == 41


def test_skill_text_documents_marker_and_resume():
    text = (SKILL / "SKILL.md").read_text()
    for needle in (
        "blocked:owner-action",
        "scripts/owner_action.py",
        "orchestrator_task_get",
        "never re-ask the owner",
    ):
        assert needle in text
    assert "orchestrator_approval_list" not in text.replace(
        "Do not use `orchestrator_approval_list`", ""
    )
