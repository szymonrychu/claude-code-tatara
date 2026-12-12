---
name: deploy-pin-apply
description: Land reviewed component PRs, release them, pin the release in agents-helmfile, apply, soak and bump the superrepo pointers. Use after implementation PRs of a spec are reviewed and green, or when a task says "release, pin, deploy, soak".
---

# Deploy, pin, apply, soak

Run by the orchestrating agent. Subagents do the edits and reviews; the leader merges, applies and soaks.

## Before you start

1. Check push access on every repo you will touch: `gh api repos/<owner>/<repo> --jq .permissions.push`. If any is false, report the missing grant to the superleader with `orchestrator_session_send` before any merge.
2. Know each repo's release mechanism. A repo whose main build cuts the semver tag: the leader merges, then waits for the tag. A repo with no release job (check `.github/workflows` and the component MEMORY.md) needs a tag push: push the tag on the merged green main commit, note it with `orchestrator_task_comment`, and file a task for the missing release job. No approval.
3. Run the helmfile smoke on current main once before you pin anything. A stale smoke script costs pin PRs later.
4. Check the free space on /workdir (`df -h /workdir`) and remove merged worktrees and stale venvs first.
5. If the permission classifier refuses an apply, push, tag or soak command, follow the classifier refusal path in `plugins/workbench/rules/approvals.md`.

## Steps

1. Merge the component PRs in dependency order (libraries first). Merge only with all checks finished and green. `gh pr merge` merges with checks pending when a repo has no required checks, so watch the checks first.
2. Wait for the main build and read the release tag: `git fetch --tags && git tag --points-at origin/main`.
3. Dispatch a sonnet subagent for the helmfile pin PR, shaped like the last pin PR: image.tag, chart version `0.1.0-main.<sha7>`, `tests/test_check_pins.py` green. Its work ends at pushed, PR open: it reports the PR URL and head sha. It never waits, polls or watches CI or the merge; the leader watches with `workbench:pullrequests-watch`. Review the pin PR as follows. Review gate: the leader (a subagent cannot wait for sub-agents) dispatches two parallel reviewer subagents (sonnet), one `Standards` and one `Spec`, each loading `mattpocock-skills:code-review` and reviewing only its axis over an explicit range `base..head` it is given. Each report starts with its heading (`## Standards` or `## Spec`) and has a line `Commit range: <base>..<head>`. Reject and re-dispatch a report missing its section or the range, or whose range head is not the pin PR's current head; never merge on it. The SubagentStop and SubagentHandback (PreToolUse) hook `review-evidence.py` blocks a reviewer that lacks a heading or the range (at least one heading; the leader checks both across the pair). Fix real findings with a fresh implementer, then re-review the new head.
4. Merge the pin PR, then apply from a private worktree of agents-helmfile at origin/main: `git -C code/agents-helmfile fetch origin && git -C code/agents-helmfile worktree add <wt> origin/main`, with `<wt>` a path under the workbench `.worktrees/` (for example `.worktrees/<name>/agents-helmfile`). The shared `code/agents-helmfile` checkout is reset by other sessions mid-apply, and a stale checkout applies nothing and says nothing. Run every command against `<wt>`: `mise run --cd <wt> diff` first, read the diff, delete the decrypted render dir the diff leaves (see Gotchas), then `mise run --cd <wt> apply --selector name=<release>`.
5. If the release you apply runs your own hive (agents-orchestrator), expect your pods to roll. Write the resume state to the task first.
6. Wait for the rollout: every deployment on the new tag, ready N/N, migrations applied.
7. Soak for at least 15 minutes (30 for orchestrator releases). The public host returns 403 to agent pods: soak with in-cluster checks (`kubectl` port-forward or service curl) and the ingress rules instead: `kubectl logs` and a Loki query for the error the change fixes (count before against after), plus ERROR or Traceback in api, dispatcher and reconciler. Soaks that need throwaway sessions or presets need a superleader: ask, do not work around it. Delete any probe session you created.
8. Record the soak evidence on the task: tags, PRs, counts, timestamps. Then remove the apply worktree: `git -C code/agents-helmfile worktree remove <wt>`.
9. Open the superrepo pointer PR for every moved submodule, merge it, and say that you own it.
10. Final review: `workbench:spec-reviewer` and `/code-review high` over the whole change, findings judged in a ruling ledger. Every reviewer brief names the absolute worktree path under review and its base branch, and requires the reviewer to read the diff and the CI status itself, never only the orchestrator summary. Push `retro.md`, close every linked step task, then archive the spec.

## Gotchas

- Commit with `git commit -F <file>`, never a heredoc on stdin.
- The gitleaks pre-commit hook can stall; if a commit has not finished in 5 minutes, check /proc for the stuck child.
- A missing git credential helper shows as "could not read Username": push with `git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push`.
- `helmfile diff` leaves a decrypted render dir in the worktree; the gitleaks scan inside `mise run apply` trips on it. Delete it between diff and apply.
- The helmfile apply runs the whole test suite first (10-15 min) and a foreground Bash call dies at 600 s: run it in the background with a watcher.
- `gh pr merge --auto` merges before non-required e2e/test jobs finish; main went red twice. Merge by hand once every check is green.
- Answer the requester with the `orchestrator_session_send` tool and its `handled` ids before `orchestrator_self_close`; an envelope in the same turn is not counted yet.
- A DB settings row can override a helmfile env value; check the setting in the web UI if a chart change has no effect.
