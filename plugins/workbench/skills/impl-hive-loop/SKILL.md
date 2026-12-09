---
name: impl-hive-loop
description: "Run an approved spec as an implementation hive: a brief file per step, one implementer subagent per step, a mandatory reviewer subagent running mattpocock-skills:code-review, hand-merge after green CI, then hand off to deploy-pin-apply. Use when a hive is told to take an approved spec into implementation."
---

# Implementation hive loop

Run by the leader. Subagents implement and review; the leader dispatches, watches CI, merges and deploys.

## Steps

1. Resume: before writing briefs, `git pull` the workbench root's `main` and read `docs/plans/<name>/` (`plan.md`, `implementation.md`); when `implementation.md` exists continue from it instead of re-planning, and when only `plan.md` exists, write `implementation.md` via `superpowers:writing-plans` before the briefs. Read decisions from the task (`orchestrator_task_get`) and never re-ask one already answered. Then run `workbench:git-worktrees-prune --name <name>` (dry run); if it lists BROKEN, run it again with `--apply` (this also removes SPENT trees of that name, KEEP stays), then recreate the removed worktrees with `workbench:git-worktrees-create` before dispatching.
2. For each plan step write a brief file `.scratchpad/<name>/briefs/<step>.md`: goal, files, test approach, LOC estimate, the PR base, and the instruction to report a `Deviations` section. Subagents read the brief, not the chat.
3. Dispatch one implementer subagent per step (sonnet; opus only for the hardest). It opens the PR and reports the PR URL plus a mandatory `Deviations` section: every place the change differs from the plan step or spec, each with its reason; `none` is an explicit answer. Reject and re-dispatch a report without the section.
4. Review gate: the leader (a subagent cannot wait for sub-agents) dispatches two parallel reviewer subagents (sonnet), one `Standards` and one `Spec`, each loading `mattpocock-skills:code-review` and reviewing only its axis over an explicit range `base..head` it is given. Every reviewer brief names the absolute worktree path under review and its base branch, and requires the reviewer to read the diff and the CI status itself, never only the orchestrator summary. Each report starts with its heading (`## Standards` or `## Spec`) and has a line `Commit range: <base>..<head>`. Reject and re-dispatch a report missing its section or the range, or whose range head is not the PR's current head; never merge on it. The SubagentStop and SubagentHandback (PreToolUse) hook `review-evidence.py` blocks a reviewer that lacks a heading or the range (at least one heading; the leader checks both across the pair). The Spec reviewer checks each listed deviation against the spec and searches the diff for unlisted ones. Both reviewers, for every suppression added in the diff (`noqa`, `type: ignore`, `eslint-disable`, pytest skip/xfail, broad `except`, gitleaks allow, weakened assertion), state whether the documented contract or error path is fixed or only the signal is silenced; a silenced signal without an owner-approved reason is a finding. Fix real findings with a fresh implementer, then re-review the new head.
5. Watch CI from the leader with a watcher started with `run_in_background`, never foreground polling. Subagents cannot wait on CI, and a foreground call dies at 600 s.
6. Merge by hand with `gh pr merge`, only after every check finished green, one PR at a time in dependency order. Never use `gh pr merge --auto`: it merges before non-required jobs finish and turns main red.
7. When every step is merged, continue with `deploy-pin-apply`.
