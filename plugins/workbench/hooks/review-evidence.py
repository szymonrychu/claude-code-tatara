#!/usr/bin/env python3
"""SubagentStop and SubagentHandback (PreToolUse) hook: review evidence gate, Claude Code only.

A subagent that invoked the Skill `mattpocock-skills:code-review` must end with a report that
carries at least one axis heading (`## Standards` or `## Spec`) and a `Commit range: <base>..<head>`
line. Otherwise the stop is blocked, or the SubagentHandback call denied (the report is
tool_input.message, checked before it reaches the leader), with the contract as the reason.
The leader checks that both axes are present across the reviewer pair and that the range
head is the PR's current head.

No-op (exit 0, no output) when `stop_hook_active` is set, when the skill was not invoked, and on
any error or unreadable input: it never blocks unrelated subagents.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKILL = "mattpocock-skills:code-review"
HEADING = re.compile(r"^\s*##\s+(Standards|Spec)\b", re.MULTILINE)
RANGE = re.compile(r"^\s*Commit range:\s*\S+\.\.\S+", re.MULTILINE)


def _events(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict):
                yield event


def _blocks(event):
    msg = event.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    if event.get("type") != "assistant" or not isinstance(content, list):
        return []
    return [b for b in content if isinstance(b, dict)]


def inspect(path):
    """Return (skill invoked, text of the last assistant turn that has text)."""
    invoked, final = False, ""
    for event in _events(path):
        blocks = _blocks(event)
        for b in blocks:
            inp = b.get("input")
            if b.get("type") == "tool_use" and b.get("name") == "Skill" and isinstance(inp, dict):
                invoked = invoked or inp.get("skill") == SKILL
        text = "\n".join(str(b.get("text", "")) for b in blocks if b.get("type") == "text")
        if text.strip():
            final = text
    return invoked, final


def _missing(final):
    missing = []
    if not HEADING.search(final):
        missing.append("a `## Standards` or `## Spec` heading")
    if not RANGE.search(final):
        missing.append("a `Commit range: <base>..<head>` line")
    if not missing:
        return None
    return (
        "Review evidence missing: your final report lacks "
        + " and ".join(missing)
        + ". Contract: review one axis over the given commit range; start the report with "
        "`## Standards` or `## Spec` and include `Commit range: <base>..<head>`."
    )


def _agent_path(payload):
    path = payload.get("agent_transcript_path")
    if isinstance(path, str) and path:
        return path
    base, agent = payload.get("transcript_path"), payload.get("agent_id")
    if isinstance(base, str) and base and isinstance(agent, str) and agent:
        return str(Path(base).with_suffix("") / "subagents" / f"agent-{agent}.jsonl")
    return None


def main(payload):
    try:
        handback = payload.get("hook_event_name") == "PreToolUse"
        if handback:
            if payload.get("tool_name") != "SubagentHandback":
                return None
            tool_input = payload.get("tool_input")
            report = tool_input.get("message") if isinstance(tool_input, dict) else None
            if not isinstance(report, str):
                return None
        elif payload.get("stop_hook_active"):
            return None
        path = _agent_path(payload)
        if not path:
            return None
        invoked, final = inspect(path)
        if not invoked:
            return None
        if handback:
            final = report
        else:
            last = payload.get("last_assistant_message")
            if isinstance(last, str) and last.strip():
                final = last
        reason = _missing(final)
        if not reason:
            return None
        if handback:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        return {"decision": "block", "reason": reason}
    except Exception as exc:  # fail open
        print(f"review-evidence: {exc}", file=sys.stderr)
        return None


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        result = main(data if isinstance(data, dict) else {})
    except Exception as exc:
        print(f"review-evidence: {exc}", file=sys.stderr)
        result = None
    if result:
        print(json.dumps(result))
