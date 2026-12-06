"""Tests for the SubagentStop review evidence gate (review-evidence.py)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[1]
HOOK = HOOKS / "review-evidence.py"
SKILL = "mattpocock-skills:code-review"


def run_hook(stdin):
    if isinstance(stdin, (dict, list)):
        stdin = json.dumps(stdin)
    return subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True)


def skill_call(skill=SKILL):
    block = {"type": "tool_use", "name": "Skill", "id": "tu-1", "input": {"skill": skill}}
    return {"type": "assistant", "message": {"role": "assistant", "content": [block]}}


def text_turn(text):
    block = {"type": "text", "text": text}
    return {"type": "assistant", "message": {"role": "assistant", "content": [block]}}


def write(path, events):
    path.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    return str(path)


def payload(path, **extra):
    return dict({"agent_transcript_path": path, "stop_hook_active": False}, **extra)


@pytest.mark.parametrize(
    ("final", "lacks_heading", "lacks_range"),
    [
        ("All good, no findings.", True, True),
        ("## Standards\nno findings", False, True),
        ("Commit range: a1..b2\nno findings", True, False),
        ("## Standard\nCommit range a1..b2", True, True),
    ],
)
def test_blocks_reviewer_missing_heading_or_range(tmp_path, final, lacks_heading, lacks_range):
    path = write(tmp_path / "t.jsonl", [skill_call(), text_turn(final)])
    proc = run_hook(payload(path))
    assert proc.returncode == 0
    out = json.loads(proc.stdout)
    assert out["decision"] == "block"
    missing = out["reason"].split("Contract:")[0]
    assert ("`## Standards` or `## Spec` heading" in missing) is lacks_heading
    assert ("`Commit range: <base>..<head>` line" in missing) is lacks_range


def test_last_assistant_message_wins_over_transcript(tmp_path):
    final = "## Spec\nCommit range: a1..b2\nno findings"
    path = write(tmp_path / "t.jsonl", [skill_call(), text_turn("all good")])
    proc = run_hook(payload(path, last_assistant_message=final))
    assert proc.returncode == 0 and proc.stdout == ""


@pytest.mark.parametrize("heading", ["## Standards", "## Spec"])
def test_passes_reviewer_with_heading_and_range(tmp_path, heading):
    final = f"{heading}\nCommit range: a1b2c3..d4e5f6\nno findings"
    path = write(tmp_path / "t.jsonl", [skill_call(), text_turn("working"), text_turn(final)])
    proc = run_hook(payload(path))
    assert proc.returncode == 0 and proc.stdout == ""


def test_ignores_subagent_without_the_skill(tmp_path):
    path = write(tmp_path / "t.jsonl", [skill_call("other:skill"), text_turn("done")])
    proc = run_hook(payload(path))
    assert proc.returncode == 0 and proc.stdout == ""


def test_no_block_when_stop_hook_active(tmp_path):
    path = write(tmp_path / "t.jsonl", [skill_call(), text_turn("done")])
    proc = run_hook(payload(path, stop_hook_active=True))
    assert proc.returncode == 0 and proc.stdout == ""


@pytest.mark.parametrize("kind", ["missing", "garbled", "no-path", "bad-stdin", "empty"])
def test_fails_open(tmp_path, kind):
    garbled = tmp_path / "g.jsonl"
    garbled.write_text("not json\n{", encoding="utf-8")
    stdin = {
        "missing": payload(str(tmp_path / "nope.jsonl")),
        "garbled": payload(str(garbled)),
        "no-path": {"stop_hook_active": False},
        "bad-stdin": "{ not json",
        "empty": "",
    }[kind]
    proc = run_hook(stdin)
    assert proc.returncode == 0 and proc.stdout == ""


def handback(message, **extra):
    base = {
        "hook_event_name": "PreToolUse",
        "tool_name": "SubagentHandback",
        "tool_input": {"message": message},
    }
    return dict(base, **extra)


GOOD = "## Standards\nCommit range: a1..b2\nno findings"


def test_handback_without_evidence_is_denied(tmp_path):
    path = write(tmp_path / "t.jsonl", [skill_call()])
    proc = run_hook(handback("all good", agent_transcript_path=path))
    assert proc.returncode == 0
    out = json.loads(proc.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    assert out["permissionDecision"] == "deny"
    assert "Review evidence missing" in out["permissionDecisionReason"]


def test_handback_with_evidence_passes(tmp_path):
    path = write(tmp_path / "t.jsonl", [skill_call()])
    proc = run_hook(handback(GOOD, agent_transcript_path=path))
    assert proc.returncode == 0 and proc.stdout == ""


def test_handback_without_skill_passes(tmp_path):
    path = write(tmp_path / "t.jsonl", [text_turn("hi")])
    proc = run_hook(handback("all good", agent_transcript_path=path))
    assert proc.returncode == 0 and proc.stdout == ""


def test_handback_derives_transcript_path(tmp_path):
    sub = tmp_path / "sess1" / "subagents"
    sub.mkdir(parents=True)
    write(sub / "agent-a7.jsonl", [skill_call()])
    stdin = handback("all good", transcript_path=str(tmp_path / "sess1.jsonl"), agent_id="a7")
    out = json.loads(run_hook(stdin).stdout)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"


@pytest.mark.parametrize("kind", ["no-agent", "no-message", "other-tool"])
def test_handback_fails_open(tmp_path, kind):
    path = write(tmp_path / "t.jsonl", [skill_call()])
    stdin = {
        "no-agent": handback("x", transcript_path=str(tmp_path / "s.jsonl")),
        "no-message": dict(handback("x", agent_transcript_path=path), tool_input={}),
        "other-tool": dict(handback("x", agent_transcript_path=path), tool_name="Bash"),
    }[kind]
    proc = run_hook(stdin)
    assert proc.returncode == 0 and proc.stdout == ""
