---
name: impl-hive-loop
description: "Run an approved spec as an implementation hive: a brief file per step, one implementer subagent per step, a mandatory reviewer subagent running mattpocock-skills:code-review, hand-merge after green CI, then hand off to deploy-pin-apply. Use when a hive is told to take an approved spec into implementation."
---

# Implementation hive loop

Run by the leader. Subagents implement and review; the leader dispatches, watches CI, merges and deploys.

## Steps

1. For each plan step write a brief file `.scratchpad/<name>/briefs/<step>.md`: goal, files, test approach, LOC estimate, the PR base. Subagents read the brief, not the chat.
2. Dispatch one implementer subagent per step (sonnet; opus only for the hardest). It opens the PR and reports the PR URL.
3. Dispatch a reviewer subagent (sonnet) per PR that runs `mattpocock-skills:code-review`. The report must say the skill was invoked; a report without it is not a review. Fix real findings with a fresh implementer, then re-review.
4. Watch CI from the leader with a watcher started with `run_in_background`, never foreground polling. Subagents cannot wait on CI, and a foreground call dies at 600 s.
5. Merge by hand with `gh pr merge`, only after every check finished green, one PR at a time in dependency order. Never use `gh pr merge --auto`: it merges before non-required jobs finish and turns main red.
6. When every step is merged, continue with `deploy-pin-apply`.
