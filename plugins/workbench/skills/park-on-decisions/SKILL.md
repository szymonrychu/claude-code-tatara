---
name: park-on-decisions
description: "Park a session cleanly when the work waits on user decisions: post each spec design question as a task decision, send missing grants to the superleader, write the resume state, confirm nothing is running and self-close. Use when a spec gate is open, a grant is missing, or the session must not sit idle waiting."
---

# Park on decisions

Never sit idle waiting for an answer. Put the questions where the user answers them, write how to resume, then close.

## Steps

1. Push what exists: the spec documents (plan.md, research/*.md) with `orchestrator_spec_push`.
2. Ask every open question as one `orchestrator_decision_ask` on the spec's task. Give each one options, a recommended answer and an LOC estimate per option. Missing grants are not decisions: send them to the superleader with `orchestrator_session_send`, naming the check that proves the grant (for example `gh api repos/<owner>/<repo> --jq .permissions.push`).
3. If you could not ask the questions on the board (no project grant, 404 on the spec), export the plan, research and a RESUME.md to `/workdir/workdir/exports/<slug>/` and say so in the report.
4. Save the unpushable work: commit it on its branch, and if it cannot be pushed, write a git bundle to `.scratchpad/<name>/branches/`.
5. Write one resume comment on the task. It names the ledger path, the branches with their shas or bundles, the open decision ids, and the next calls in order, starting with the check that tells the resumer whether the blocker is gone.
6. Confirm that no subagent is running and nothing is uncommitted (`git status` in each touched worktree). Say both in the report.
7. Report to the requester in one short message: what is done, which decisions are open, where the resume comment is.
8. Mark the requester's message handled with the `orchestrator_session_send` tool (`handled` ids), then call `orchestrator_self_close`. A `<session-send handled=..>` envelope in the same response is counted only at turn end, so self_close returns 409.

## On resume

- Re-read each decision's answer from the task (`orchestrator_task_get` open_decisions and decisions). Never take an answer from a summary or handoff.
- If the superleader reports a grant applied but the check still fails, report that to the superleader once, with the failing check, record the state on the task, then park again.
