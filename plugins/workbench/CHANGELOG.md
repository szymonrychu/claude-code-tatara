# Changelog

## v5.6.0 - 2026-12-12

### Features

- workbench: park-on-decisions marks owner-only blockers and resumes from task_get (S-306) (083e4f9)

### Other

- chore: bump agents-orchestrator to v16.17.2 and agents-helmfile (S-301 claim while saving) (c7ace5d)
- chore: bump agents-taskboard to v1.1.0 and agents-helmfile (S-306) (fc0a71e)

## v5.5.2 - 2026-12-12

### Fixes

- guard-bash ignores heredoc and print text that only mentions blocked commands (strict grammar; S-327). Restart the session after upgrading so the new guard loads.
- workbench: guard-bash matches executed text, not heredoc or quoted data (S-327) (31e9c3c)
- workbench: guard-bash drops heredoc bodies only when provably data (S-327) (5a6d169)
- workbench: guard-bash fails closed on odd heredoc delimiters and trailing commands (S-327) (76108d3)
- workbench: guard-bash drops heredoc and print text only by a strict grammar (S-327) (69b6a48)
- workbench: guard-bash rejects printf options and early heredoc ends (S-327) (82451eb)

## v5.5.1 - 2026-12-12

### Fixes

- workbench: subagent briefs end at PR open, leader watches CI (S-326) (8a7cb1d)

### Other

- chore: bump kagent-claude-code to v0.1.0 (750db9f) (54ca05c)
- chore: bump agents-webhook to v0.8.0 and agents-helmfile (S-318 raw webhooks) (379f1f9)
- test: workbench: catch "wait until green" phrasing in brief guard (S-326) (0c279fc)

## v5.5.0 - 2026-12-09

### Features

- add kagent-claude-code component (c3f6cec)

### Fixes

- workbench: guard-bash honours a Go approval for an exact cluster-scoped kubectl delete (S-295, T-1351) (772cc96)
- workbench: guard-bash approval fetch follows no redirects and no proxy (S-295) (0210032)

### Other

- chore: workbench: list kagent-claude-code in mise aggregates and architecture doc (10871f5)
- docs: architecture: use AGENTS.md role text for kagent-claude-code (366119f)

## v5.4.1 - 2026-12-09

### Fixes

- workbench: spec-reviewer can run code-review (S-307) (8f6719e)

### Other

- chore: code: bump agents-orchestrator to v16.16.1, any-mcp-tatara-plugins to v0.80.0 and agents-helmfile to f7cc57d (S-271) (2f3e9e3)
- chore: code: bump agents-orchestrator to v16.16.2 and agents-helmfile to 2f73c4b (S-230) (1a92c47)
- docs: single-agent sessions compact; handoff only for multi-agent leaders and rotation (19d9f91)
- docs: rules: every task needs a spec, ideas included (S-292 D1377) (507d970)
- chore: code: bump submodule pointers for S-292 (T-1334) (430a31c)
- chore: code: bump taskboard to v1.0.1, app-connector to v2.5.1 and agents-helmfile to f25ec0a (S-292 review fixes, T-1341, T-1342) (685eb88)
- chore: code: add any-sdd submodule (S-296 step 2) (#148) (95c72b4)
- chore: code: bump agents-orchestrator to v16.17.1 and agents-helmfile to cd13411 (S-298, T-1361) (a1a8ee2)
- chore: code: bump any-sdd to v0.1.1 and any-rag to v0.7.0 (S-296, T-1392) (42010c8)

## v5.4.0 - 2026-12-08

### Features

- workbench: deviations section and suppression contract check (S-256) (6652cf1)
- workbench: git-worktrees-prune skill (S-279) (06dcc8b)

### Fixes

- git-worktrees-prune: guard symlinked repo entries, document caveats, strengthen dry-run tests (26dd88b)

### Other

- docs: workbench: classifier refusal path in approvals, flow and deploy-pin-apply (S-230, T-1270) (3308c33)
- docs: workbench: dedupe classifier refusal path, clarify wording (S-230) (3a03688)
- chore: submodules: S-264 agents-taskboard v0.28.2, agents-helmfile pin (24d62c3)
- chore: code: bump agents-orchestrator to 2537cd9 (v16.12.0) and agents-helmfile to fc19687 (S-169) (aa06786)
- docs: workbench: tidy S-256 review wording (cfbc99e)
- chore: code: bump agents-orchestrator to v16.16.0 and agents-helmfile to b4da635 (S-230) (56e49b4)
- chore: any-rag: bump pointer to v0.6.0 (S-272) (#141) (a15414e)
- docs: workbench: prune worktrees after finishing and on resume (S-279) (2b66a9b)
- docs: impl-hive-loop: explicit prune order on resume (S-279) (6d5be31)
- chore: drop stray uv.lock (S-279) (4791acf)

## v5.3.3 - 2026-12-07

### Fixes

- release: drop a private term from the v5.3.2 changelog (S-260) (719b432)

### Other

- chore: submodules: S-269 pointers (orchestrator v16.11.1, taskboard v0.27.1, web v5.18.1, common v1.3.0, plugins v0.78.0, helmfile pins) (bb22247)
- docs: workbench: impl-hive-loop resume step reads docs/plans before re-planning (S-234) (20af012)
- docs: workbench: tighten impl-hive-loop resume step (S-234) (829ac9d)

## v5.3.2 - 2026-12-07

### Fixes

- hooks: run generic pre-commit hooks in a pre-commit-managed env (S-216) (a50fc14)
- rules: S-255 review findings: park-on-decisions description, chat carve-out, global never-ask scope, wider operational list (a4a7981)
- park-on-decisions: grant failures go back to the superleader (a0c15c8)

### Other

- chore: submodules: orchestrator v16.3.0 and helmfile pin (T-1129) (cc65759)
- chore: submodules: agents-helmfile pointer for S-216 (b5d3ca7)
- chore: rules: link-less non-owner chats, notice carries open question count (S-187) (4dff7eb)
- chore: rules: owner-DM marker questions: links (S-248) (f592584)
- chore: rules: owner DM links preset wording, name link pages (S-248) (55837a8)
- chore: code: bump agents-orchestrator 16.5.1, agents-helmfile pin (S-160) (efe47fc)
- chore: submodules: any-rag to v0.2.0 + auto-tag release job (S-249, T-1167) (#115) (927c94f)
- chore: submodules: S-187 pointers (connector, taskboard, orchestrator, plugins, helmfile) (a4f782a)
- chore: submodules: S-248 pointers (orchestrator v16.6.0, helmfile pin) (d1405fa)
- chore: submodules: S-248 pointers (orchestrator v16.6.1, helmfile pin) (a945629)
- docs: rules: owner DM relays bare lab links only (S-252) (1ed3a0e)
- docs: rules: S-252 owner DM links_only, memory entry, approvals wording (61f5d1b)
- chore: submodules: S-251 pointers (orchestrator v16.8.0, taskboard v0.25.0, web v5.17.0, common v1.2.0, plugins v0.76.0, helmfile pin) (65f576e)
- chore: submodules: pin orchestrator pointer to v16.8.0 (7c272fc)
- docs: rules: S-255 autoapprove operational steps (65e9ed3)
- chore: submodules: S-255 pointers (plugins v0.76.1, helmfile pin #287) (e8b528f)
- chore: submodules: pin any-rag to v0.3.0 (S-254 answer-quality round) (3ec04e7)
- docs: dreaming: update a preset id, note schedule-only customizations (T-925) (9791dc8)
- chore: submodules: S-252 pointers (orchestrator v16.9.1, matrix-connector v3.0.0, helmfile pin) (fadda82)
- chore: submodules: any-rag v0.4.0 (S-250 mind-map links) (4bac5b8)
- chore: submodules: S-179 pointers (wrapper v0.26.0, orchestrator v16.10.0, plugins v0.77.0, schedule v0.13.0, helmfile pin) (b38ddd7)
- docs: rules: owner DM direct reply may be short prose (T-1220) (56f7115)
- chore: submodules: any-rag v0.5.0 pointer (S-270 multitenancy) (1a83ca0)
- chore: submodules: S-179 agents-helmfile connector 3.0.1 pin, agents-matrix-connector v3.0.1 pointers (6b2c4a5)
- docs: workbench: handoff_submit field sets and 422/no_peers recovery (S-260) (232fc4e)
- docs: workbench: handoff submit epoch requirement, no_peers async note, scoped test (S-260) (18f8c19)
- docs: workbench: handoff_submit field-set error is client-side, not 422 (S-260) (d445e3f)

## v5.3.1 - 2026-12-06

### Fixes

- workbench: gate SubagentHandback on review evidence (S-217) (65a5793)
- workbench: review findings on handback gate (S-217) (717884d)

## v5.3.0 - 2026-12-06

### Features

- rules: usage limit notices (S-101) (ca83357)
- skills: deploy-pin-apply, park-on-decisions, research-to-task-comment, impl-hive-loop (643096e)
- add any-rag submodule and Go exception to hard rules (897fb25)
- workbench: review evidence gate in skills and SubagentStop hook (S-217) (2d7f628)

### Fixes

- skills: quote frontmatter descriptions, clean up apply worktree (a2ecf99)
- workbench: review-evidence findings (S-217) (9799ee9)

### Other

- chore: submodules: bump wrapper, orchestrator, tatara-plugins, helmfile pointers for S-100 (0e1bf99)
- chore: submodules: bump wrapper, orchestrator, helmfile pointers for S-113 (dcaae3b)
- chore: submodules: bump orchestrator to v15.5.2 and helmfile pin for S-113 fix wave (e3745ab)
- chore: submodules: bump orchestrator to v15.5.5, tatara-plugins, helmfile pin for S-114 (c70febb)
- chore: submodules: bump agents-common v0.24.0, schedule v0.11.0, webhook v0.6.0, web v2.4.0, helmfile pins for S-101 (a42a6e3)
- chore: submodules: bump orchestrator v15.6.2, web v2.4.1, helmfile pins for S-101 final review (d19e7f4)
- chore: submodules: bump agents-web v5.2.2, helmfile pin for S-127 (ca1f805)
- docs: dreaming: spec first with research and plan, then task linked to it (fdbc319)
- docs: rules: spec first with research and plan, then the task linked to it (S-140) (5fbe989)
- chore: submodules: bump agents-web v5.7.0, helmfile pin for S-139 (dfbc6a2)
- chore: submodules: bump agents-web to include S-139 phone tab test (c730e49)
- docs: dreaming: watermark-only dream spec carries research.md and plan.md (T-925) (b4e75df)
- docs: rules: chat-bound sessions ask questions and approvals in chat (T-945) (44d46e8)
- docs: rules: reconcile superleader approval relay with chat-bound rule (575e780)
- docs: rules: except chat-bound sessions from numbered-line ban (0237567)
- chore: submodules: bump agents-taskboard, agents-web, agents-helmfile to main (S-141 T-924) (36af6d4)
- docs: rules: spec status in_progress is server-set (S-182) (862b978)
- chore: code: bump agents-helmfile, agents-taskboard, agents-web pointers (S-182, S-183) (a99b687)
- docs: flow: implementation hives claim spec and update step tasks (752565c)
- docs: flow: item 8 first-turn spec claim and step lifecycle (4eb8881)
- docs: flow: name live plan step tools in items 7 and 8 (652d7d6)
- chore: code: bump pointers for S-183 (orchestrator v15.9.0, plugins v0.72.0, helmfile #260) (b118d34)
- docs: rules: owner DM is not chat-bound; relay only unanswered links (6bd007b)
- docs: workbench: list the S-196 skills in the plugin README (21a7dc9)
- docs: dreaming: items go to plan.md as a real plan, request.md holds only the request (191fa22)
- docs: dreaming: wrap lines, ref on prompt-update steps (c83c2d5)
- chore: pointers: agents-matrix-connector v2.2.1, agents-helmfile pin (S-203) (7ad9121)
- chore: workbench: add component agents-openwebui-connector (5195dbb)
- chore: pointers: S-214 Open WebUI session chat pins (789308d)
- chore: pointers: S-215 session event hooks (orchestrator v15.12.0, taskboard v0.21.1, plugins, helmfile pin) (4c462f1)
- chore: pointers: agents-helmfile S-128 soak memory (3160d64) (a503dae)
- docs: dreaming: optional step 3b (improvement specs) for dream-agents and dream-infrastructure (00499ac)
- docs: dreaming: 3b creates the dated spec if missing; fix measured base size (c2fb5cf)
- docs: dreaming: 3b never creates the dated spec; keep candidates reader on empty runs; measured size (60b5b6e)
- docs: dreaming: clarify 3b insertions 2 and 6, measured size (612949f)
- docs: dreaming: 3b insertion 2 runs step 4 dated spec; rewrap; measured size (06ffc4c)
- chore: code: bump agents-boox-sketch to v0.23.0 (S-140 spec field on task create) (b5cc928)
- docs: record any-rag component, mise aggregates, gitmodules url (bea4da1)
- chore: submodules: bump orchestrator, wrapper, helmfile for S-186 (fe6b911)
- chore: submodules: bump wrapper 0.25.4 and helmfile pin (S-186 T-1069) (2849c08)
- chore: remove agents-openwebui-connector component (S-219 step 7) (ea8ead2)
- chore: submodules: bump S-219 pointers (orch 16.1.0, web 5.15.1, plugins v0.75.1, helmfile 881ba1f) (c80f9de)
- chore: submodules: bump any-rag to v0.1.0 (5b62196, S-229) (eb14780)

## v5.2.0 - 2026-11-28

### Features

- rules: MVP-first plans, LOC estimates, test levels and buckets, complexity lint (S-99) (9a8c059)
- workbench: subagent wait and large read guards in hooks core (f5844cd)
- agents: effort, maxTurns, disallowedTools and omitClaudeMd frontmatter (S-100 step 11) (59fcc1f)
- rules: route leader rules to the workbench:flow skill, keep core rules in AGENTS.md (e94ac44)

### Fixes

- final review findings (S-74) (a940db2)
- rules: restore reworded rules, tighten new S-99 text, baseline and gate wording (d689633)
- restore taskboard rule phrases, keep AGENTS.md under 24000 bytes (293d7c0)
- agents: raise reviewer maxTurns to 50 (251f879)
- rules: core review rule and flow-skill load rule, reword stale flow refs (78922bd)

### Other

- chore: bump agents-taskboard (v0.13.1) and agents-helmfile pointers (S-78) (a9c0880)
- chore: bump submodule pins for S-79 (T-628) (23008f6)
- chore: bump agents-helmfile pointer for S-82 local compose stack (T-651) (4f04bf3)
- docs: rewrite dreaming for hive dream runs (S-83 step 19) (aa3e61d)
- test: update dreaming docs file list after rewrite (4b28b5d)
- chore: bump code/ pins to main tips after S-71 release 2 (T-664) (00e559a)
- docs: fill dreaming primary preset table for six projects (S-83 step 21) (a1ad0da)
- docs: identify dream primary presets by id only (6ea7689)
- docs: per-room dream watermarks, idempotent CONFLICT decisions, reload before cleanup (542ca58)
- chore: bump agents-helmfile to 15ea776 (T-719 delivery modes pins) (d9a12d1)
- chore: bump submodule pointers (S-99 tests-mvp-optimization) (fe67cb2)
- chore: rules: require subagent plus mattpocock-skills:code-review on all code work (839885c)

## v5.1.0 - 2026-11-21

### Features

- doctor: footprint baseline script and superpowers v7.0.2 drift check (S-74)
- rules: flow items 10-13: task classes, native mechanics, tests earn their place, review (S-74)
- agents: spec-reviewer agent, which may write only the retro file (S-74)
- hooks: opt-in verify-on-stop Stop hook running the repo test task (S-74)
- workbench-lite: new 1.0.0 portable user-scope plugin pack (S-74)

## v5.0.0 - 2026-11-13

### Breaking

- rules: rules and ground rule 1 move to the vanilla superpowers flow (2315a3fd)
- hooks: verify-recorder and subagent-commit-guard retire (a7fe2e01)
- workbench: the plan-run agents and worktree-create/-merge are removed (e5a3ac79)

### Features

- workbench: per-improvement scratchpad/logs names and .worktrees/<name>/<repo> for git-worktrees helpers (a728ea23)
- pill: study PDF skill with pure-pip render, NAS delivery and kubectl cp into a pod (d657b5f1, f6ba191d)

### Fixes

- pill: full-width figures, wrapping long URLs, footer frame that fits (4b579231)

### Other

- rules: taskboard decisions and task lifecycle, secrets model, server specs and plan steps, research flow uses mind maps, spec approval before implementation (#9, #10, #14, #16, #18, #25, #27, 1636981e)

## v4.0.0 - 2026-10-31

### Breaking

- workbench: the flow skills (discovery, plan, plan run, interrogation, debugging and review flows) and the plan writer agent retire; the development flow is the vendored superpowers 7.0.0 fork in `plugins/superpowers`, and this plugin keeps the tooling it dispatches (7a27212)
- ticket: `ticket.py`, its subcommands and the plan templates move to `plugins/superpowers` (0c876d5)

### Features

- init: a template update keeps the retired flow paths out (1da23b1)

## v3.0.0 - 2026-10-31

### Breaking

- refactor: ticket: S5 retire the task machinery, epic skills and old templates (b76f992)
- plan-run: S12 plan-run skill replaces epic-run (0c02389)
- agents: S13 plan-writer, plan-flow implementer, reviewer and merger; planner, record-writer, retro-writer, scope-auditor retired (0e7b265)

### Features

- cloud: make the workbench work in Claude Code cloud sessions (89ab4a3)
- scripts: calibration lib for expected minutes and tokens per storypoint (94572e6)
- lint: em dash lint over the whole tracked tree, no path exempt (e353f03)
- workbench: main_checkout, scratchpad and logs resolvers (a779240)
- hooks: protect-files denies edits that add an em dash, in every harness (d0915ce)
- ticket: points, expected and actual fields on every task, filled by calibration (9aa4a1a)
- rules: housekeeping rules in every AGENTS.md; orchestrator is the accountable supervisor (043b0a1)
- scripts: test and flake-hunt logs land in the main checkout .logs (24919f8)
- agents: implementer, reviewer, planner discipline (list, read once, no test tampering, ask) (4ba30da)
- hooks: guard-bash denies git commit messages with an em dash (7b981e3)
- ticket: new-task requires --points; lint reports tasks without points (f537948)
- hooks: spill capped bash output to .logs/bash-output in the main checkout (0ace961)
- scripts: agent_usage lib for per-agent transcript time and tokens (8a35468)
- scratch: pin .scratchpad and .logs as the only scratch locations (10b287d)
- hooks: agent-usage-recorder writes one usage record per subagent to .logs/agents (c9b15a7)
- planner: points gate, new-task --points everywhere (956c333)
- epic-run: prompt run markers and reviewer pointsActual (97b4dcb)
- ticket: stamp measured actuals and points_actual at task done (41e2b02)
- ticket: actuals --backfill recovers usage records from harness transcripts (9e451f9)
- ticket: retro writes RETRO.md's tasks table and deltas in delivery order (a3b5940)
- ticket: deltas reports estimate against actual per task, MdAPE and the bucket table (33596e4)
- retro: retro-writer fills RETRO.md's Retro table and Improvements; planner reads retro history (dd9762a)
- agent_usage: legacy transcript matcher for unmarked implementer and reviewer transcripts (eb07cbf)
- calibration: points_for_minutes maps legacy minutes to the nearest SEED bucket (ca8830a)
- retro-writer: record.md input and migrated-epic bootstrap path (c0abe24)
- retro: read each epic's agent records once and order undated tasks by verified_head (daf9ab1)
- ticket: migrate --dry-run maps old-scheme tasks to the template keys (904ed69)
- ticket: migrate write path, one commit per changed epic with RETRO.md (3cc9cae)
- epic-migrate: thin skill over ticket.py migrate, retro and deltas (4b54410)
- start-development: S1 plan, implementation-plan and retro templates (8599c9e)
- ticket: S2 plan core commands: slug, new, check, path, rename, old-format refusal (ba80069)
- ticket: S3 claim and worktrees read plan.md and gate on rung and implementation plan (b1eb340)
- ticket: S4 done, close and reap gate on retro.md; close moves the plan to done (d37304b)
- ticket: S7 ticket.py migrate converts old epics to plans (8810482)
- start-development: S11 skill and references describe the plan flow (23df930)

### Fixes

- scm: use REST instead of GraphQL for GitHub so PR skills work in cloud sessions (ef85c50)
- hooks: em dash test constant uses the escape, not the character (5cb3a81)
- hooks: fall back to TMPDIR when the main checkout is unwritable (2cfce07)
- docs: every new-task command line carries --points (aa204bb)
- test: neutral path in default_transcripts_dir test (1de816d)
- ticket: default transcripts dir derives from the main checkout (4b27328)
- plugin: README new-task span uses the real required flags (e963250)
- migrate: a done epic with no RETRO.md counts as changed (1e6c59c)
- run-tests: suite temp dirs in a mktemp dir outside any checkout (a28332f)
- run-tests: exit 2 when the suite temp dir cannot be created (db1ad54)
- workbench: plan terms in worktree-create integration(), drop the legacy epic/task key shim in the usage recorder (c581d0f)

### Other

- docs: memory: record the REST-only GitHub adapter decision (bd34594)
- test: marketplace: assert one shared version instead of pinning 1.0.0 (3187a99)
- refactor: hooks: single EM_DASH constant (844e9e4)
- docs: plugin: name housekeeping rule in README rules list, pin with test (3fa787c)
- style: hooks: ruff format core.py (46e8578)
- docs: scripts: agent_usage docstring names no literal config-dir path (ed9bb75)
- style: tests: ruff format test_ticket_files.py (3bc3800)
- test: lean-flow: references/retro.md is the eighth kept reference (393ebc2)
- docs: plugin: README ticket.py commands match the tool (2caa216)
- refactor: agent_usage: one records_for path and non-creating logs dir; marker contract test (e46b3fa)
- docs: memory: record the housekeeping-rules-estimates decisions (abf7744)
- test: agent_usage: fix verifier fixture name (1dd83dd)
- style: calibration: wrap long test table (f39c0dc)
- docs: tickets: migrate mapping without retired key names (2e627ac)
- refactor: ticket: retire deltas legacy minutes rows (Q10) (a461cea)
- style: ticket: wrap deltas docstring (8213388)
- style: migrate: wrap docstring line (0ee8cd3)
- docs: memory: record the epic-and-task-migration-skil decisions (1fe0f84)
- style: run-tests: wrap long test line (0eb3907)
- docs: memory: record the test-temp-dirs-outside-the-c decisions (ff5b2d5)
- docs: plans: plan-flow-rework plan and implementation plan (9e516cb)
- test: start-development: S6 chunk 1 green: drop pins on removed templates and commands, unlink deleted templates (5bc9f85)
- refactor: hooks: S8 usage records keyed by plan and role; calibration gone (4be05e5)
- test: workbench: S10 chunk 2 green: exempt the migrator from retired-word pins, drop the three-part marker pin (21ab6d6)
- test: workbench: S14 chunk 3 green: re-pin interrogate and worktree-merge tests, lint fixes (8e75e37)
- docs: skills: S15 kept skills speak of plans, plan tree and plan-run (91f68d4)
- docs: S16 rules, AGENTS.md, CLAUDE.md, READMEs, harness doc and plugin metadata describe the plan flow (4f2e3d0)
- test: S17 retirement pins for the whole epic flow (6794473)
- docs: memory: S18 plan flow replaced epics and tasks (e0f506e)
- test: workbench: S18 chunk 4 green: the generated plan index is no longer ignored (b0868ef)
- docs: plans: plan-flow-rework retro (95f11ad)

## v2.0.0 - 2026-10-24

### Breaking

- refactor: plugin: remove the Workflow runtime, heartbeat skill and hook-evidence (83470c4)
- chore: plugin: retire verifier, triage and claude_json scripts (5ba62c8)
- agents: lean implementer, reviewer, scope-auditor and planner; retire spec-reviewer and quality-reviewer (e5c3732)

### Features

- ticket: task trees and branches are <epic>-<task>; worktrees keeps a live legacy record (08c26f1)
- worktrees: python worktree_path uses the config-dir layout (d0a8243)
- worktree-merge: contained check with patch-equivalent fallback and verify on nothing-to-merge (e5d6eeb)
- ticket: ticket_names lookup replaces name parsers (d775941)
- worktree-create: epic integration trees created at the claim (981adca)
- ticket: epic integration branch is the base for task trees, continue gate and run args (7ce4d10)
- ticket: move done checks the integration chain and sweeps every tree and branch (0e2e427)
- plan-execute: land each released task on the epic branch in the run (180c3f4)
- ticket: close command and landing-mode continue gate (3fc4095)
- plan-execute: land outcomes - contained, re-conflict, legacy tree name (2fe628f)
- ticket: refuse epic and task names whose branches would collide (4923ac6)
- plan-execute: take landed task diffs from its recorded fork point (d909519)
- plan-execute: forward merges of a remediated dependency go through the epic branch (50fda39)
- hook-probe: cache probe and hook-evidence --cache verdict (0a7b694)
- estimator: fitted parameter file, library and refit CLI (432a220)
- heartbeat: quiet by default, --report-every, opt-in --eta (dda0b73)
- continue: auto-accept judgement-free findings and --launch one-shot relaunch (2aa49f9)
- verify-task: bound every run, targeted command, one base run, sha-checked prev-head (08b3a85)
- ticket: estimate command, agent-time Time line, per-role actuals (e596eaf)
- validate-tasks: fail todo tasks that verify with the full suite; planner sizing rule (a6cc92e)
- plan-execute: targeted verify only, sha-only prev-head, two verifies per repo, critical-path start order (3653ea8)
- plan-execute: carry ACs to implementer, resolve renamed test refs by acEvidence/substring (8112f60)
- verify: --exclude-ref gates dependents only on lines they wrote (fa771f9)
- plan-execute: review tiering - requirement to tier call, doc/test-only skip, light scoped re-review (2050fa1)
- verify: one haiku triage call per verify-task run (34491c4)
- plan-execute: release dependents of medium-only tasks (D8) (909f873)
- plan-execute: audit reads task files, settled AC rows on haiku, merge and land on haiku (69923f7)
- init: single instance-owned path list drives template-history cleanup (e0fb748)
- init: update command merges template tooling without template docs (9b52a98)
- init: update resolves generated conflicts and aborts cleanly (f65b915)
- init: update handles unrelated history via --base and a temporary graft (cf9f2fb)
- template-update: skill that updates a workbench from the template (2f9cb5b)
- verify-task: --timeout is one shared deadline (540 s) across all commands (578b0d4)
- plan-execute: medium-only task releases dependents but is not landed in-run (D8 amended) (f4e64f5)
- lint: personal-allow.local.json adds project allow entries (3cb95c7)
- init: license every plugin with the chosen holder (4c774eb)
- init: record project vocabulary in the personal allow file (e9abd52)
- tests: template marker skipped once the workbench is initialised; shared is_initialised (c9889c6)
- init: refresh backfills project-vocabulary allow entries (17ee455)
- ticket: drop the run-loop and approval-ledger subcommands and the estimator (7b187e8)
- ticket: lean ten-key task frontmatter; check, index and existing drop owns and provides (eb34f79)
- ticket: tasks emits dependency order and the lean task fields (a2d4a60)
- ticket: task subcommand records a task's status, verified head and a dated note (473ae95)
- ticket: one integration tree per epic; close and move done drop the per-task landing gates (25f3996)
- ticket: lint requires Requirement, an AC, verify, files, acyclic depends_on and design Decision coverage (e5dfc3c)
- ticket: design template drops Contracts, the research ledger table and approval ids; path drops approvals (e6046d0)
- start-development: lean flow - SKILL.md under 150 lines, seven references, epic-run loop (75c3372)
- epic-run: add epic-run skill with structure test and registration (e8caa0b)

### Fixes

- lint: call the pinned pytest binary in lint:config-dir (d5fcc6a)
- tests: parse pre-commit config with the stdlib (b20a8bc)
- tests: copy .gitignore into the init fixture and isolate the XDG git ignore (f7259f6)
- tests: hermetic git identity and version probes for CI runners (35390a5)
- worktrees: lazy workbench import in common, name AC tests (1d9b3ca)
- ticket: dry-run sweep lists integration branch once (0f7c697)
- close: rerun after failed main verify refreshes close.json; cover rebase conflict (75bdccb)
- close: keep recorded baseAfter on rerun (ae4aaf6)
- close: use prior baseBefore only on a rerun (31db166)
- land-outcomes: cited test names, rebase reproduce step in land prompt (5b3cf92)
- plan-execute: land prompt contained cue matches merge.py output; re-conflict add and rebase --continue (720949e)
- land-outcomes: reword handback and rulable comment (80e36c9)
- ticket: apply-run refuses discovered tasks whose branch name clashes (b7d4fd3)
- ticket: drop duplicate ticket_names left by the rebase onto name-lookup (5b68491)
- sweep: guard swept branch/tree names, validate merge --name, quote land flags (0dd8a31)
- continue: name AC tests, strengthen processOnly/ARM assertions, print auto-accept once (e5ec85e)
- verify-task: dedupe timeout evidence, name AC tests (d7962ed)
- triage: name verify tests per ACs, drop debt-marker words from prompt (f3b11ba)
- flow-speed: rename estimator fixture task that tripped the personal-term lint (a7eff71)
- flow-speed: wrap over-long assert in test_ticket_run (E501) (a9f950d)
- flow-speed: emit --return for the continue --run --launch line in non-Claude harnesses (56be25e)
- init: update detects merge in linked worktrees; tests named per acceptance conditions (ae39c75)
- flow-speed: private suite lock for continue-launch tests (cc58b97)
- flow-speed: ticket tests expect the estimate_by and actual_roles fields and the helper's targeted verify (1b035f6)
- template-update: name AC tests, say how to get commit and template sha (efddaf2)
- tests: rename init_engine helpers to init_helpers so it no longer shadows the e2e helpers in one pytest run (d87b383)
- estimator: one full-suite command split shared by estimator and plan lint (89d34a4)
- continue: --launch lands only with a real verify command (361cebb)
- launch-land-verify: name AC tests, reword docstring (deccdc9)
- launch-land-verify: line length (560074c)
- init-update: keep ignored notes, refuse mismatched --url and option-like flags (0c61e73)
- verify-task: cap triage by the shared deadline; name deadline tests per AC (c936fbd)
- template-update: describe the default template URL instead of spelling it, for the personal-term lint (1b4755a)
- plan-execute: quote and validate refs and paths in verifier shell commands (74ff985)
- plan-execute: dependents of a held medium-only task wait for the ruling before landing; reword comments (71cf152)
- plan-execute: make the medium-only hold transitive so dependents merge every unlanded held ancestor (62d3ec5)
- lint: secrets scan skips gitlink checkouts (0e72af0)
- tests: conditional skipif marker; targeted node runs no longer trip stale-id check (cd09935)
- tests: list harness-target tests in TEMPLATE_ONLY; uncounted skip in shell tests (ffa59e4)
- init: refresh stages only the allow file (6eefb2d)
- init: refuse first run when root LICENSE is missing (c0ea5ad)
- start-development: readers of the retired split reviewers and the lean planner (ce46d81)
- agents: keep the EnterWorktree prohibition on one line so the builtin-worktree guard reads the negation (15675c8)
- start-review: one reviewer is the only path; no dispatch of the retired split reviewers (c7f25f3)
- skills: repoint Plan inputs to start-development phase 1; tests read the lean SKILL.md (5e2cbaa)
- start-development: keep the EnterWorktree negation on one line in worktrees.md (8789362)
- start-development: phase 4 states the reviewer's verify-first order and background dispatch of every agent (ceac461)
- epic-run: name ticket.py literally (87e00ad)
- epic-run: pin dispatch shapes, reviewer order, background in skill and test (9cf0bf6)
- root: drop stale refRunners entry and pin it in test_root_config (e0a4094)
- root: keep refRunners key empty; reword task template reuse line (908e141)

### Other

- test: ticket: name the single-hyphen worktree tests and pin the legacy record (c0ebe65)
- plan-execute: epic run expects <epic>-<id> worktrees, accepts recorded legacy <epic>--<id> (43ffdf7)
- test: plan-execute: epic-prefixed single-token titles for the pinned AC refs (598869f)
- worktree_path: config-dir layout shared with the Python twin (0cd730d)
- merge.py: land in the worktree that has base checked out, verify before fast-forward, epic close (7531225)
- merge.py: nothing-ahead cleanup runs from the target tree; name target tests per acceptance (2098b12)
- test: worktree-merge: fix fixture call (12c3758)
- test: worktree-merge: name contained tests per acceptance (e73f9b6)
- Name lookup: required test names, reap-all no-ticket test, neutral legacy comment (2539831)
- test: worktree-create: name integration tests per acceptance (66aa071)
- test: ticket: name epic-base-wiring acceptance tests; add refresh and legacy MERGE tests (2afac1f)
- test: close: private suite lock so close tests run under an outer suite-lock; drop stray uv.lock (4f0a59c)
- style: ticket: ruff format (5ce0d2a)
- test: plan-execute: pin fork point in TDD revert recipe (d548f3e)
- test: plan-execute: pin fork point after landing; reword two phrases (f2e2131)
- test: plan-execute: pin forward-merge landing cases by name; reword ruling comment (4139c68)
- ticket.py: persist task fork_point from apply-run, export forkPoint (0af037f)
- test: name fork-point ACs and cover args forkPoint (fb64a5a)
- docs: worktree, ticket, hook and implementer references use <epic>-<task>, integration tree and landing (ed75367)
- docs: fork_point is recorded at landing; pin tickets and worktrees reference lifecycle (38c1c8c)
- docs: start-development: describe the epic integration worktree lifecycle and close order (1cf35a1)
- docs: start-development: name AC tests, document close refusal and pin run-handback landing (09063cf)
- docs: reword escalated-task landing sentence (ce48cdf)
- docs: epic integration worktree lifecycle in READMEs, AGENTS and plan-execute fallback (b3bebf4)
- docs: fallback close wording (5c33890)
- Pin README and fallback epic lifecycle; drop double-hyphen form from fallback (f9c9ad9)
- test: guard against the harness built-in worktree feature; describe per-task worktrees (fcc8bfe)
- test: builtin worktree guard names, per-pattern absence exemption (91536e3)
- test: ticket: pin the never-EnterWorktree sentence, not the bare tool name the guard forbids (ba81b5e)
- test: name sweep-guard tests per the task ACs, assert exact HEAD-branch sweep (2c35ccc)
- Close entry docs: epic close via ticket.py close only; single LEGACY_SEP (85da43f)
- test: name close-entry-docs tests per ACs, pin conflict-only merger role (54a5d09)
- docs: worktree-merge: avoid unresolvable scripts/ticket.py path reference (cb6b59e)
- test: estimator: add named acceptance tests AC2-AC9 (3a1ea04)
- test: heartbeat: name quiet-mode tests per acceptance conditions (51c74a3)
- test: heartbeat: AC tests live in test_heartbeat_run.py (6058748)
- test: heartbeat: fix started event shape (b28fd17)
- test: ticket: name estimate acceptance tests (65c5cb8)
- test: planner-sizing-rule: name tests to the acceptance refs (b90c434)
- test: ac-evidence: name tests per AC refs, pin resolution order and renamed-tests fixture (76eee18)
- test: ac-evidence: give AC3 its evidence entry (1f6bbfb)
- test: gate-provenance: name tests after the AC evidence refs (5af4a66)
- test: review-tiering: name tier-scope tests by AC evidence slug (dd3dbe8)
- test: review-tiering: name tier-scope tests exactly as the acceptance refs (e621a7d)
- style: triage: wrap prompt line (4e33d73)
- test: plan-execute: name medium-release tests after their acceptance conditions (bae1f36)
- docs: flow: estimates, actuals, continue --launch, release rule in flow references (67a7ea4)
- docs: flow: fix wording pinned by doc tests (2645281)
- test: flow-docs: name doc tests per acceptance conditions (cdc9324)
- test: plan-execute: name audit-context tests after their acceptance conditions, pin forward-merge haiku (f26be92)
- test: init: update conflict tests named per acceptance conditions; cover rename wiring end to end (7221ebf)
- test: init: unrelated-history tests named per acceptance conditions (a9f0020)
- test: e2e: init cleanup and init:update round trip on a real template copy (1be9a6d)
- docs: point README at template-update skill, record decisions (cb97b45)
- docs: readme: init:update flags go after the -- separator, like the other mise examples (217e844)
- test: flow-speed: pin task-first prompt order and record the CACHE none probe decision (c566915)
- test: flow-speed: name the prompt-order pin prompt-order-follows-probe-verdict (0894fff)
- test: name full-suite examples test per AC (7937ba8)
- style: ruff format verify-task (33eea02)
- test: init-update: name update-safety tests after their acceptance conditions (322a9ee)
- test: plan-execute: pin merge-base base-ref quoting (4409cc7)
- test: update: existing template remote keeps its URL (a8d9524)
- docs: memory: drop the duplicated 2026-10-20 plugin-load probe entry (c862bb6)
- test: lint: allow fixture denylist json (0ab3bef)
- docs: skills: init and component-add state local-bare limits and the --path move (2559d28)
- style: wrap two long lines (d7b265c)
- test: e2e: init and component add leave lint and test green (08327f3)
- test: init: fix refresh staging test setup (7d33ee4)
- test: e2e: put full green-tree proofs behind slow marker and mise run e2e (40a76e5)
- test: ci: pin check, e2e and secrets jobs (404c442)
- test: ticket: drop run-loop tests pinned to the removed workflow tooling; lint decide/amend with ticket.py lint (a69435d)
- style: ticket: format the task subcommand and its test (5e487c8)
- refactor: ticket: amend commits only the task file; its fixture writes no approvals.json (de0d4ca)
- test: start-research: drop the two tests pinning the retired verifier agent (pinned removed by test_retired_verifier) (dcec6c4)
- test: harness: assert reviewer.toml rendered, verifier agent retired (86bc992)
- style: start-development: wrap the background-dispatch pin under the line limit (1bb9321)
- style: epic-run: wrap long test string (8a113bb)
- refactor: plugin: drop retired plan-execute wording from skills, hooks, rules (f03e32f)
- refactor: plugin: lean-flow wording in epic-move, worktree-create, worktree-merge, start-review (306e4ac)
- docs: root: bring AGENTS, CLAUDE, README and docs to the lean epic-run flow (0b4b42c)
- docs: root: fix test line length and README leftovers (807e5a8)
- docs: plugin: epic-task-create lists only real new-task flags, with doc test (9cf83fa)
- docs: plugin: epic-run skips done tasks; one report cap per role; implementer acEvidence field; reviewer description (7736931)
- refactor: ticket: judge merged tasks by verified_head only; drop dead _task_contained branch lookup and _write_task changed param (81facab)

## v1.0.0 - 2026-10-20

First release of the template's plugin. Copied from the workbench plugin v2.1.0, split into a core plugin and optional packs, and depersonalized.

### Features

- Development flow with one approval gate, an approval ledger, file-based epic tickets and research skills
- Tiered review with a script+haiku verifier, gated review and debugging flows
- Verification hooks that tie every test run to the committed HEAD
- Per-subagent worktree isolation and deterministic plan execution
- Read-only diagnostic subagents and destructive-command guardrails
- Optional packs (infra, observability, secrets) enabled through the root marketplace
