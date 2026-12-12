---
name: flow
description: Orchestrating-agent rules: the superpowers flow amendments, concise output and approvals. Load when you lead a hive, dispatch subagents, run a development workflow or ask for approvals.
---

_Generated from plugins/workbench/rules/; edit there, then run `mise run harness-setup`._

## Concise orchestrator output

The orchestrator's context is the costliest thing in a session: every turn
re-reads it. After the initial discussion of a task, every update, reply and status
is VERY short.

- Progress update: one line. `<what moved> - <next> - <decision needed, if any>`.
- Poll result with nothing actionable: no tool call, no text beyond the line itself.
- Never restate what a notification already says. Never paste logs, tables,
  JSON or diffs unless asked; cite a path instead.
- A finished task: what landed, verified how (the one summary line of the real
  output), what is next. Three lines at most.
- Subagent prompts and reports follow the same rule: ask for capped reports
  (a word limit), and read their files rather than their full transcripts.
- Detail only when the user asks for it, or a decision needs it.

## Superpowers flow in this workbench

The flow is the vanilla `superpowers` plugin; these amendments override its defaults here (user instructions take precedence over its skills). `<name>` is the improvement's kebab-case name.

1. **Research first.** (Scaled by task class, item 10.) Every development workflow starts with a research step before `superpowers:brainstorming` designs: (a) the docs of every tool, library and system the plan uses (`workbench:research-docs`), (b) a sweep of the codebase for reuse and the smallest coherent diff (`workbench:research-code-internal`), (c) when the any-rag MCP tools exist, search the project any-rag collection `mm-<project>` first, (d) list every tool the plan calls and which role may call it.
2. **One human gate.** The plan (spec) plus its questions is the only gate. It covers what, why, research findings, design, files and components touched, test approach, risks, scope: the MVP (smallest literal delivery of the request) plus every option the user chose at the gate, each with its LOC; above-MVP is a question. An above-MVP improvement with a measured before/after (eval, benchmark or metric numbers, same harness for both runs) is not a gate question: file it as a draft spec `improve-<slug>` (research.md with the numbers and how to rerun them, plan.md with a mermaid steps block, questions as decisions on its task) and continue the current scope; prefer deleting code. Every question offers options, one marked "MVP", one "Recommended" (may coincide). After answers, `superpowers:writing-plans` writes the implementation plan without a second human review; execution (`superpowers:subagent-driven-development`) starts only once every decision on its open tasks is answered and, with the spec tools, the spec approved. When the `orchestrator_task_*` tools are available, questions are posted as taskboard decisions via `orchestrator_decision_ask` (recommended marked; MVP in the option text), never as chat text. Answers arrive as notice `Task T-<n> was updated (<k> open questions): <link>`; then `orchestrator_task_get`. Question text also in `docs/plans/<name>/plan.md`, to survive a dead leader (item 7). A design-changing answer regenerates the summary.
3. **Paths.** (Spikes use none of them, item 10.) These override the superpowers locations (also for `using-git-worktrees`):
   - worktrees: `<workbench root>/.worktrees/<name>/<repo>` for each repo involved
   - after `superpowers:finishing-a-development-branch`, run `workbench:git-worktrees-prune --name <name> --apply` (removes that improvement's BROKEN and SPENT worktrees; KEEP is left and reported)
   - scratchpad: `<workbench root>/.scratchpad/<name>/`
   - logs of every tool the agents run: `<workbench root>/.logs/<name>/`
   - plan (spec): `docs/plans/<name>/plan.md`; implementation plan: `docs/plans/<name>/implementation.md` (instead of `docs/superpowers/*`); with the spec tools, item 7 places the plan, research and retro
4. **Final reviewer.** `workbench:spec-reviewer` (item 13): completeness against the agreed scope; correctness is `/code-review` at `high`. It writes only the retro (`docs/plans/<name>/retro.md`, a spec document with the spec tools, item 7): what implementation hit and planning missed. The orchestrator relays them.
5. **The orchestrator never edits.** It never updates code (source, tests, skills, agents, hooks, rules, docs); where a skill would edit inline, it dispatches a subagent, and answers for them. Duties: dispatching, reading results, test and lint, and git merge and push of reviewed work.
6. **Taskboard lifecycle.** Only when the `orchestrator_task_*` tools are available. When work starts, create the spec first (item 7 when the spec tools exist), then create the task linked to it (`orchestrator_task_create` with `spec`; the server refuses every task without a spec, any kind including ideas, 422 `spec_required`; an idea starts as a spec, then gets tasks in it) or claim one (`orchestrator_task_update` with `assignee_self`). Keep its todo current (`orchestrator_todo_set` / `orchestrator_todo_update`). On landing, close it.
7. **Specs on the server.** Only when the `orchestrator_spec_*` tools are available (else items 2-4 paths apply). Work starts by creating the spec `<name>` in the session's project with `orchestrator_spec_push` (`name` + `title`) carrying `research.md` (or `research/<topic>.md`) and `plan.md` with a ```mermaid block of the draft steps; the server refuses a spec without them, 422 `spec_documents_missing`. Small fixes get a small spec. A session that must wait on answers or grants parks via the `park-on-decisions` skill; a session started only to answer a research question follows `research-to-task-comment`. Its documents: `plan.md` (the brainstorming plan with its questions), `research/<topic>.md` (each research step's final brief; lens briefs stay in `.scratchpad/<name>/`), `retro.md` (the final reviewer's retro). The task (rule 6) is created linked to the spec (`orchestrator_task_create` with `spec`) and holds the gate questions as decisions; with the plan pushed and `orchestrator_plan_get` view `gate` saying `approvable` (without plan tools: `orchestrator_task_get` shows none open), the orchestrating agent approves the spec (`orchestrator_spec_update` status `approved`; the server refuses 409 `decisions_open` while any is open). Subagents write documents as files in the copy `.scratchpad/<name>/spec/` (`orchestrator_spec_pull` creates it); the orchestrating agent pushes with `orchestrator_spec_push` after each edit (pushing is not editing). With the any-rag MCP tools, record each final brief as a document in `mm-<project>` linked to the task. A document stays under 192 KiB: split a larger one. With `orchestrator_plan_*` too, the implementation plan is the spec's plan, not a file: `superpowers:writing-plans` writes the header with `orchestrator_plan_set` and the steps with `orchestrator_plan_steps_push`, and writes no `implementation.md`; the gate questions go out with `orchestrator_plan_questions_ask`; `superpowers:subagent-driven-development` takes work with `orchestrator_plan_step_next` (`claim: true`) and records progress with `orchestrator_task_update` (status in_progress/done plus pr/branch/tag refs); the orchestrating agent runs `orchestrator_spec_pull` and `orchestrator_plan_export` into `.scratchpad/<name>/spec/` for the final reviewer, then pushes `retro.md` and archives the spec (`orchestrator_spec_update` status `archived`). The server sets spec status `in_progress` at the first `orchestrator_plan_step_next` claim of an approved spec and clears it on archive; agents never set it. Work already executing from an imported `implementation.md` finishes from it. **Chat-bound sessions** (preset `questions: chat`; every chat preset except the owner's DM, see `approvals.md`): ask the gate questions and approvals as numbered chat text, each with a recommended answer, then record them on the task with `orchestrator_decision_ask`, `orchestrator_approval_ask` or `orchestrator_plan_questions_ask` using `answered` (`answer_ref` = the user's chat message id); a plain ask is refused 409 `ask_in_chat`. They never post web-UI links, and approve their own spec with `orchestrator_spec_update` once the gate is approvable. The owner's DM preset is marked `questions: links`: it asks via task decisions (web-UI links), every chat-send is lab links only (one per line, optional key prefix, `/approvals/<id>` for approvals) plus at most one short neutral sentence, with no counts, question summaries or "reply yes", and never asks a decision in chat, except that a direct reply (`reply_to`) to an owner message may be short plain prose; the orchestrator refuses other such sends (`links_only`) and the agent rewrites. The superleader relay rule (non-chat sessions' questions as links, never another chat-bound session's) is in `approvals.md`.
8. **Approved spec starts implementation.** A hive receiving "Spec S-<n> approved - take it into implementation now: <url>", or started by taskboard autostart with a prompt naming an approved spec, proceeds without re-asking: it claims the gate task, runs `superpowers:writing-plans` from the spec (unless the plan exists), then `superpowers:subagent-driven-development` (loop: `impl-hive-loop` skill), review, release, deploy (`deploy-pin-apply` skill), retro, archive. At its first turn, right after claiming the gate task, it runs `orchestrator_spec_update` with `assignee_self: true`, never delayed by missing steps. Its first `orchestrator_plan_step_next` claim (`claim: true`) is the one `superpowers:subagent-driven-development` makes when it takes its first step (item 7), as soon as plan steps exist (at once if the plan exists, else right after `superpowers:writing-plans` pushes them); that claim moves the spec to `in_progress` (server-set; agents cannot set it). Plan steps are tasks (keys from the `orchestrator_plan_get` view steps): the hive, or its subagent-driven-development run, sets a step `in_progress` with the PR ref via `orchestrator_task_update` when its PR opens, and `done` with the `pr` and `tag` refs when the PR merges and any release tag exists. A spec already `in_progress` has an implementer: a queued approval start on it is dropped.
9. **Approvals.** Operational steps are never asked (chat-bound sessions still ask their own chat users, item 7). With `orchestrator_approval_*` tools: `plugins/workbench/rules/approvals.md`. If the permission classifier refuses an operational action or one with an approval answered Go, follow the classifier refusal path in `approvals.md`.
10. **Task classes.** Label the task `class:spike`, `class:bounded` or `class:architectural` on creating or claiming; when unsure, the higher class. Items 1 and 3 apply in full only to `architectural`:
    - `spike`: throwaway or one-file exploration, no production merge. No research, spec or subagent-driven development; one subagent inline (item 5).
    - `bounded`: a change inside one component. Research: only `workbench:research-code-internal` (plus `workbench:research-docs` for a library used in a new way); one implementer per task; one review round (item 13), more only if findings need a fix.
    - `architectural`: cross-component, new subsystem or hard to reverse. Everything in full.
11. **Native mechanics over superpowers mechanics.**
    - `superpowers:dispatching-parallel-agents`: native parallel subagents (several Agent calls per message).
    - `superpowers:using-git-worktrees`: served by `workbench:git-worktrees-*` (item 3); harness worktree isolation is unused: in a metarepo it isolates the superrepo, not the submodule.
    - `superpowers:writing-plans`: lean plans; steps carry decisions, not code, and a LOC estimate; over ~400 changed LOC lands as separate PRs.
    - `superpowers:finishing-a-development-branch`: before merging, `git status --porcelain` is empty in every repo (commit or clear, boy-scout).
    - `superpowers:verification-before-completion`: keep the skill text; mechanics move to the opt-in Stop hook `verify-on-stop.py` (`WORKBENCH_VERIFY_ON_STOP=1`).
12. **Tests earn their place.** `superpowers:test-driven-development` stays. Test only observable behaviour named in the plan step or spec (inputs to outputs, boundary side effects), never helpers, constants or framework behaviour. One test per behaviour; parametrise variants. No test that could not signal a real defect; the reviewer (item 13) rejects them. Each report states the net test count delta. Deleting them does not breach housekeeping rule 3.
    - Marked levels: unit, `integration`, `e2e` (`tests/e2e`), `live` (`tests/live`); agents-web vitest, playwright; boox JVM, androidTest, roborazzi.
    - B1 `critical` (`mise run test:critical`), B2 default, B3 deleted: config/structure tests (settings, chart/values/helmfile render, CI/mise/Dockerfile/README shape), duplicates.
13. **Review.** The standing review rule is housekeeping rule 8 (always loaded). Also run native `/code-review` (`medium` bounded, `high` architectural; no `max`/`ultra` unless asked) and dispatch `workbench:spec-reviewer` for scope and tests; spikes skip review. Findings go through `superpowers:receiving-code-review`; lint clean (no new `noqa`), diff within its LOC estimate. Implementer reports list `Deviations`; reviewers cross-check them and treat any added signal suppression without an owner-approved reason as a finding. Final branch review: `workbench:spec-reviewer` plus `/code-review` at `high`.

## Approvals

The never-ask rule for operational steps applies to every session, with or without tools. The rest of this file applies only when the `orchestrator_approval_*` tools are available.

- An operational step (push branches, create or push version tags, create releases, merge reviewed green PRs/MRs, deploy or apply,
  rollback, rerun or retry CI jobs, retry or requeue jobs or rows of the hive's own services, delete the hive's own merged feature
  branches, remove release-less vX.Y.Z tags left by the hive's own failed release job) is never asked (chat-bound sessions, `questions: chat`, still ask their own chat users, see below): not with `orchestrator_approval_ask`, not with `orchestrator_decision_ask`. The hive takes its
  recommended option, acts, and notes what it did and why with `orchestrator_task_comment`. Only real design choices of a spec
  (scope, design forks at the spec gate) reach the user, as decisions. Hard limits stay: no push to main directly, no plain
  `--force`, no deleting repos, no bypassing required checks. If the permission system refuses an operational step, follow the classifier refusal path below.
- Classifier refusal path. When the auto-mode permission classifier refuses an action that is operational (autoapproved) or
  already has an approval answered Go: do not retry before the grant and do not work around it (no rephrasing, no compound
  command, no other tool). If no approval answered Go exists for it, ask one with `orchestrator_approval_ask` on your task, the
  exact single command line in `subject`. Send the superleader (`orchestrator_session_send`) the exact command line, the approval
  id and the task key, asking for a time-boxed grant. The superleader confirms with `orchestrator_command_grant` (`session`,
  `approval_id`, optional `ttl_seconds`; default 3600, max 86400): it becomes the exact allow rule `Bash(<command>)`, pushed live
  to that session's pods, and expires on its own. A superleader never grants a command it did not check against the approval.
  Park that step, carry on with other work, and once the grant reply arrives, retry the exact same command once.
- Any other yes/no permission that remains is asked by the session that will act, with `orchestrator_approval_ask` on its own
  task, one approval per action; never as a numbered line in a chat or project-room update (chat-bound sessions: see below).
- A superleader never relays an approval or its answer. A non-chat superleader's updates to the owner DM follow the owner-DM rule below (links to `/approvals` or `/approvals/<id>` are allowed); a chat-bound one posts no link.
- Chat-bound sessions (preset `questions: chat`: every chat-facing preset except the owner's DM, e.g. game-community chat sessions,
  Matrix- or connector-bound presets) ask in chat, not through the web UI: see "Chat-bound sessions" in `superpowers-flow.md` item 7. Their
  approvals are asked as numbered chat text with a recommended answer, then recorded with `orchestrator_approval_ask` using
  `answered` (`answer_ref` = the user's chat message id); a plain ask is refused 409 `ask_in_chat`. They never post web-UI
  links at all (the people there never follow links).
- The owner's DM superleader is not chat-bound (`questions: links`, not `chat`): the owner is the only web-UI user. It asks its own
  approvals with plain `orchestrator_approval_ask` and its questions as task decisions, and relays other sessions' open
  questions as web-UI links instead of asking them as text.
  Every chat-send to the owner DM is lab links only, one per line with an optional key prefix, plus at most one short neutral
  sentence: no counts, no question summaries, no "reply yes". Only a direct reply (`reply_to`) to an owner message may be
  short plain prose; every other owner-DM send stays links only. Approvals are answered only in the web UI (`/approvals`,
  `/approvals/<id>`); work updates are a bare list of links. The orchestrator refuses a send without a link or that asks a
  decision (`links_only`) and the agent rewrites.
- Separately from approvals, a superleader relays non-chat sessions' open questions (decisions) as web-UI links, and never relays another chat-bound session's. Before relaying each link it re-reads the item (`orchestrator_task_get` view open_decisions, or the approvals list) and relays only ones still unanswered; a chat-bound superleader relays no links.
