#!/usr/bin/env python3
"""SubagentStop hook: review evidence gate, Claude Code only.

A subagent that invoked the Skill `mattpocock-skills:code-review` must end with a report that
carries at least one axis heading (`## Standards` or `## Spec`) and a `Commit range: <base>..<head>`
line. Otherwise the stop is blocked with the contract as the reason. The leader checks that both
axes are present across the reviewer pair and that the range head is the PR's current head.

No-op (exit 0, no output) when `stop_hook_active` is set, when the skill was not invoked, and on
any error or unreadable input: it never blocks unrelated subagents.
"""

from __future__ import annotations

import json
import re
import sys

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


def main(payload):
    try:
        if payload.get("stop_hook_active"):
            return None
        path = payload.get("agent_transcript_path")
        if not isinstance(path, str) or not path:
            return None
        invoked, final = inspect(path)
        if not invoked:
            return None
        last = payload.get("last_assistant_message")
        if isinstance(last, str) and last.strip():
            final = last
        missing = []
        if not HEADING.search(final):
            missing.append("a `## Standards` or `## Spec` heading")
        if not RANGE.search(final):
            missing.append("a `Commit range: <base>..<head>` line")
        if not missing:
            return None
        reason = (
            "Review evidence missing: your final report lacks "
            + " and ".join(missing)
            + ". Contract: review one axis over the given commit range; start the report with "
            "`## Standards` or `## Spec` and include `Commit range: <base>..<head>`."
        )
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
