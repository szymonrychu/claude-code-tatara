"""Subagent briefs end at PR open; only the leader waits on CI or merge.

The "Subagents do not wait" guard denies a subagent's Monitor, background Bash, sleep and
polling loops. A brief that asks a subagent to watch CI or wait for a merge burns turns on
denials, so every brief ends at "pushed, PR open, report the URL and head sha" and the leader
watches with workbench:pullrequests-watch.
"""

import re
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]

# Skills that dispatch subagents which open or push to a PR.
BRIEF_SKILLS = ("impl-hive-loop", "pullrequests-review-loop", "deploy-pin-apply")
STOP = "ends at pushed"
NO_WAIT = (
    "never waits, polls or watches CI or the merge; "
    "the leader watches with `workbench:pullrequests-watch`"
)

WAIT_VERBS = (
    re.compile(r"\bwatch(es|ing)?\s+(the\s+)?(ci|pipelines?|checks?|builds?)\b", re.I),
    re.compile(
        r"\bwait(s|ing)?\s+(for|on)\s+(the\s+)?(ci|pipelines?|merges?|checks?|(main\s+)?builds?)\b",
        re.I,
    ),
    re.compile(r"\bmerge and wait\b", re.I),
    re.compile(r"\buntil\s+(\w+\s+){0,3}green\b", re.I),
    re.compile(r"\bpoll(s|ed|ing)?\b", re.I),
    re.compile(r"\bMonitor\b"),
    re.compile(r"\brun_in_background\b"),
    re.compile(r"\bsleep\b", re.I),
)

# A hit is leader-owned when its line names the leader, or when it is listed here.
# (file relative to the plugin, substring of the line, why only the leader acts on it)
ALLOWED = (
    (
        "skills/pullrequests-review-loop/SKILL.md",
        "description: \"Poll an automated PR reviewer's reviews",
        "the skill is run by the calling (leader) agent, which polls the reviewer",
    ),
    (
        "skills/pullrequests-review-loop/SKILL.md",
        "1. **Poll.** Run the script",
        "procedure step run by the calling agent, not by the fixer subagent",
    ),
    (
        "skills/pullrequests-review-loop/SKILL.md",
        "grace window (a couple of poll rounds,",
        "procedure step run by the calling agent",
    ),
    (
        "skills/pullrequests-review-loop/SKILL.md",
        "(`onHead` flips to false on the next poll)",
        "describes the calling agent's next poll",
    ),
    (
        "skills/pullrequests-review-loop/SKILL.md",
        "4. **Re-poll and repeat, bounded.**",
        "procedure step run by the calling agent",
    ),
    (
        "skills/pullrequests-review-loop/SKILL.md",
        "reviewer time to react to the new head (poll every few minutes",
        "procedure step run by the calling agent",
    ),
    (
        "skills/deploy-pin-apply/SKILL.md",
        "so watch the checks first.",
        "step 1 merges the component PRs; the skill header says the leader merges",
    ),
    (
        "skills/deploy-pin-apply/SKILL.md",
        "2. Wait for the main build and read the release tag",
        "step 2 follows the leader's merge in step 1",
    ),
    (
        "skills/flow/SKILL.md",
        "Poll result with nothing actionable",
        "flow is the orchestrating agent's own output rule",
    ),
    (
        "agents/scm-shepherd.md",
        "to poll several across trees at once.",
        "a read-only status snapshot across repos; the agent body runs no wait or loop",
    ),
)
# The leader's waiting tool itself: it documents its own polling.
ALLOWED_FILES = {"skills/pullrequests-watch/SKILL.md": "the leader's CI watcher"}


def scanned() -> list[Path]:
    """Return every shipped skill and agent file.

    Returns:
        list[Path]: skills/*/SKILL.md and agents/*.md under the plugin.
    """
    return sorted([*PLUGIN.glob("skills/*/SKILL.md"), *PLUGIN.glob("agents/*.md")])


def allowed(rel: str, line: str) -> bool:
    """Tell whether a wait-verb line is leader-owned.

    Args:
        rel (str): file path relative to the plugin.
        line (str): the matching line.

    Returns:
        bool: True when the line names the leader or is listed in ALLOWED.
    """
    if re.search(r"\bleader\b", line, re.I):
        return True
    return any(rel == f and sub in line for f, sub, _ in ALLOWED)


def test_brief_skills_carry_the_stop_at_pr_open_contract():
    for name in BRIEF_SKILLS:
        text = " ".join((PLUGIN / "skills" / name / "SKILL.md").read_text().split())
        assert STOP in text, name
        assert NO_WAIT in text, name


def test_no_subagent_directed_wait_on_ci_or_merge():
    hits = []
    for path in scanned():
        rel = path.relative_to(PLUGIN).as_posix()
        if rel in ALLOWED_FILES:
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if any(v.search(line) for v in WAIT_VERBS) and not allowed(rel, line):
                hits.append(f"{rel}:{n}: {line.strip()}")
    assert not hits, "\n".join(hits)


def test_every_allowlist_entry_still_matches_a_line():
    for rel, sub, _ in ALLOWED:
        lines = (PLUGIN / rel).read_text().splitlines()
        assert any(sub in line and any(v.search(line) for v in WAIT_VERBS) for line in lines), (
            rel,
            sub,
        )
    for rel in ALLOWED_FILES:
        assert (PLUGIN / rel).is_file(), rel
