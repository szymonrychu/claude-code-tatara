#!/usr/bin/env python3
"""Mark an owner-only blocker on the gate task: label plus an exact-command approval."""

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

LABEL = "blocked:owner-action"
TIMEOUT = 10


class UpstreamError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"{status}: {body}")
        self.status = status
        self.body = body


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def client_key(command: str) -> str:
    return "owner-action:" + hashlib.sha256(command.encode()).hexdigest()[:16]


def _call(method, url, token, session, body=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Authorization": f"Bearer {token}", "X-Orch-Session": session}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with _OPENER.open(req, timeout=TIMEOUT) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise UpstreamError(e.code, e.read().decode(errors="replace")) from None


def mark(base_url, token, session, task, command, title, context="") -> dict:
    task_url = f"{base_url.rstrip('/')}/agent/v1/tasks/{task}"
    current = _call("GET", task_url, token, session)
    labels = list(current.get("labels") or [])
    if LABEL not in labels:
        for attempt in (0, 1):
            try:
                _call(
                    "PATCH",
                    task_url,
                    token,
                    session,
                    {"version": current["version"], "labels": labels + [LABEL]},
                )
                break
            except UpstreamError as e:
                if e.status != 412 or attempt == 1:
                    raise
                current = _call("GET", task_url, token, session)
                labels = list(current.get("labels") or [])
                if LABEL in labels:
                    break
    approval = _call(
        "POST",
        f"{task_url}/approvals",
        token,
        session,
        {
            "title": title,
            "subject": command,
            "context": context,
            "client_key": client_key(command),
        },
    )
    return {
        "task": task,
        "label": LABEL,
        "approval_id": approval.get("id"),
        "url": approval.get("url", ""),
    }


def main(argv) -> int:
    p = argparse.ArgumentParser(prog="owner_action.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mark")
    m.add_argument("--task", required=True)
    m.add_argument("--command", required=True)
    m.add_argument("--title", required=True)
    m.add_argument("--context", default="")
    try:
        args = p.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if not args.command.strip() or "\n" in args.command or "\r" in args.command:
        print("owner_action: --command must be one non-empty single line", file=sys.stderr)
        return 2
    url, token, sid = (
        os.environ.get(k) for k in ("ORCH_AGENT_URL", "ORCH_AGENT_TOKEN", "ORCH_SESSION_ID")
    )
    if not (url and token and sid):
        print(
            "owner_action: ORCH_AGENT_URL, ORCH_AGENT_TOKEN and ORCH_SESSION_ID must be set",
            file=sys.stderr,
        )
        return 2
    try:
        result = mark(url, token, sid, args.task, args.command, args.title, args.context)
    except UpstreamError as e:
        print(f"owner_action: upstream refused ({e.status}): {e.body}", file=sys.stderr)
        return 3
    except (urllib.error.URLError, OSError) as e:
        print(f"owner_action: request failed: {e}", file=sys.stderr)
        return 3
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
