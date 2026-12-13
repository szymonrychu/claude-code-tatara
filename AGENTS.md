# Workbench

## What this repository is

This is a **workbench metarepository**: a thin superrepo whose real content lives in git
submodules under `code/`, plus shared skills, rules and documentation that support
development across the components. It is a working root, not a place for code.

- The submodules ARE the code. Every substantive change happens inside a `code/<component>`
  submodule, which is its own independent repo with its own tests, `MEMORY.md` and
  `ROADMAP.md`.
- This superrepo carries no build of its own for components. It pins submodule commits and
  hosts cross-cutting workbench material; the tooling lives under `plugins/`.

Bootstrap and refresh submodules:

    git submodule update --init --recursive     # first checkout
    git submodule update --remote               # advance each to its tracked branch

Each submodule tracks a branch (see `.gitmodules`). Work inside a submodule on its own
branch, land on that submodule's default branch, then commit the moved pointer here.

<!-- workbench:project:begin -->
## What this project is building

A Python reimplementation of tatara-new: a decentralised set of small microservices connected by a real queue, decoupled from Kubernetes APIs, replacing the monolithic Go codebase; it starts from claude-code-wrapper, with an orchestrator microservice next.

## Components (code/)

| Submodule | Lang | Role | Build |
|-----------|------|------|-------|
| claude-code-wrapper | python | HTTP microservice that runs long-lived interactive Claude Code sessions under PTYs and exposes turns, an SSE event stream and lifecycle hooks | `mise run --cd code/claude-code-wrapper test` |
| any-mcp | python | MCP server that exposes any API as MCP tools through a plugin system (stdio and streamable HTTP) | `mise run --cd code/any-mcp test` |
| agents-orchestrator | python | Web UI and headless API orchestrating Kubernetes pods of claude-code-wrapper agents: sessions, round-robin dispatch, chat history (Python backend, React frontend, helm chart) | `mise run --cd code/agents-orchestrator test` |
| agents-helmfile | generic | helmfile managing namespace agents: CNPG database and the agent-orchestrator release, applied with local mise tasks | `mise run --cd code/agents-helmfile test` |
| agents-web | typescript | Web UI of the agents system (React/MUI SPA served as static files by nginx-unprivileged), reaching each backend (agent-orchestrator first) through its documented HTTP API on one host | `mise run --cd code/agents-web test` |
| agents-common | python | Python library shared by the trigger services (agents-webhook, agents-schedule): settings, Postgres pool, migrator, guarded queue transitions, orchestrator client, run tracker | `mise run --cd code/agents-common test` |
| agents-webhook | python | Python microservice with its own Postgres database that receives GitHub/GitLab PR, issue and comment webhooks and Grafana alerts, queues them FIFO with dedup and limits, and starts agent clusters from presets through the orchestrator API | `mise run --cd code/agents-webhook test` |
| agents-schedule | python | Python microservice mapping cron schedules to presets; fires agent clusters through the orchestrator API; own database | `mise run --cd code/agents-schedule test` |
| agents-matrix-connector | python | Python microservice with its own Postgres database: connects to the Matrix homeserver as a bot user, auto-discovers Messenger chats bridged by mautrix-meta, applies allow/deny rules and routes allowed chats to agents-orchestrator sessions | `mise run --cd code/agents-matrix-connector test` |
| any-mcp-tatara-plugins | python | Bucket of platform-specific any-mcp plugins grouped into topic subdirectories, installed by any-mcp from a git repo, subdirectory and ref (terraform-module-like source notation) | `mise run --cd code/any-mcp-tatara-plugins test` |
| agents-usage | python | Python microservice with its own Postgres that collects Claude plan usage windows (5-hour, weekly) pushed by the agents' claude-code-wrapper statusLine relay, with a lazy CLI probe as fallback, and records session start/end marks; serves current, history and marks for the orchestrator's usage gate and the web UI | `mise run --cd code/agents-usage test` |
| agents-history | python | Python microservice with its own Postgres that stores and searches historical agent session logs (transcripts) exported by agents-orchestrator, with retention cleanup and user-only delete; serves read and search to superleaders | `mise run --cd code/agents-history test` |
| agents-taskboard | python | Python microservice with its own Postgres: tasks, decisions answered once, todo, comments and history for users and agents; agents reach it through an orchestrator relay, user answers notify the asking session | `mise run --cd code/agents-taskboard test` |
| agents-app-connector | python | Python microservice with its own Postgres and a PVC: client-plugin connector for user devices; plugin sketch pairs Boox devices, takes sketch uploads, translates them into versioned markdown specs through a sketch-translator agent session, streams progress and hands specs off to sessions | `mise run --cd code/agents-app-connector test` |
| agents-boox-sketch | kotlin | Kotlin Android app for BOOX e-ink tablets: pen board with pages, multi-page sketch upload to agents-app-connector, spec panel, hand-off; signed APKs on GitHub Releases | `mise run --cd code/agents-boox-sketch test` |
| agents-vault | python | Python microservice with its own Postgres that owns secret values: write-only versioned entries stored as immutable Kubernetes Secrets, entry labels, per-session pins and garbage collection; users manage entries on the web listener, the orchestrator resolves and pins references on the service listener | `mise run --cd code/agents-vault test` |
| agents-mindmap | python | Python microservice with its own Postgres (pgvector) that stores research mind maps per project: nodes, versioned growth, edges, links to tasks and specs, directions, full-text and semantic search, an outbox notifier and an embedder; three listeners (web, delegate, service) behind the orchestrator relay | `mise run --cd code/agents-mindmap test` |
| any-rag | go | Standalone system-agnostic RAG tool: one Go binary serving CLI, MCP (stdio, HTTP), HTTP API and web UI over SQLite or Postgres, with OIDC and push/pull sync | `mise run --cd code/any-rag test` |
| any-sdd | go | Standalone spec-driven development tool: one Go binary serving CLI, MCP (stdio, HTTP), HTTP API and web UI over SQLite or Postgres, with OIDC, multitenancy and push of specs into any-rag | `mise run --cd code/any-sdd test` |
| kagent-claude-code | go | kagent 1.x BYO A2A agent (Go) that runs Claude Code headless on the owner's subscription OAuth token, credential injected by a kagent EgressPolicy; image on Harbor | `mise run --cd code/kagent-claude-code test` |

## Component hard rules

- Python only, except web frontends (TypeScript), the Android app agents-boox-sketch (Kotlin) and the standalone tools any-rag, any-sdd and kagent-claude-code (Go).
- Services talk only through the queue or HTTP APIs; the only shared state is one service's own database, where each table has exactly one writer and queue tables change rows only through status-guarded updates.
- Deploy only semver-tagged images (X.Y.Z); never a sha tag; a component's main build releases the semver tag before helmfile pins it.

## Highest-risk surface

Running interactive Claude sessions: PTY control, hooks and credentials.

## Forge

Origins are on GitHub: changes land through pull requests (PRs), via `gh`.
<!-- workbench:project:end -->

## Ground rules

1. **Development flow.** The vanilla superpowers plugin governs all work
   (`superpowers:using-superpowers`); workbench skills and agents are helpers to it.
   Non-trivial work starts with `superpowers:brainstorming`, `superpowers:writing-plans`
   writes the plan, and `superpowers:subagent-driven-development` or
   `superpowers:executing-plans` runs it. Reviews run native
   `/code-review` plus `workbench:spec-reviewer` (flow skill, item 13), findings through
   `superpowers:receiving-code-review`, failures
   through `superpowers:systematic-debugging`, and the branch lands through
   `superpowers:finishing-a-development-branch`. In harnesses other than Claude Code, invoke
   the skills by their bare names. The workbench amendments (research step first, one human
   gate, paths under `.worktrees/`, `.scratchpad/`, `.logs/` and `docs/plans/<name>/`,
   final-review retro, the orchestrator never edits) are in the `workbench:flow` skill
   (bare `flow` elsewhere) and override the superpowers defaults.
2. **Always use subagents, with an explicit model.** Set the model on every dispatch:
   research opus; implementation sonnet, opus only for the hardest tasks; review sonnet;
   very complex architecture decisions fable; mechanical relays and classifiers: haiku;
   everything else (lookups, summaries, merges, monitoring) sonnet. Never use a stronger model when a weaker one
   suffices. On other harnesses use the harness's strongest or default equivalents of these
   tiers.
3. **Finish the whole scope and nothing outside it.** Implement everything asked, to the
   letter: never skip, "all" and "each" mean all and each. If it needs a missing subsystem,
   build the subsystem. Difficulty changes sequencing, never whether it gets done. The only
   acceptable non-delivery is a genuine blocker: name it and ask. Never cut corners or reduce
   scope (see "Housekeeping rules": full scope). Do not widen scope; a tangent gets exactly
   one line, "noted, not doing now: <thing>", and work continues. When the any-rag MCP tools exist,
   also record it, and every option deferred at a spec gate, as an any-rag document (`ingest`) in
   collection `mm-<project>`: topic "Deferred: <idea>" (the prefix is how dreaming finds these
   documents), meta status=seed, a body line "Reopen when: <condition>", and `set_meta`
   `ref.<s-n|t-n>=informs` for the spec or task it came from. Dreaming reopens them.
4. **Never report waiting.** "Waiting", "holding", "blocked", "nothing to do yet" are a
   signal you have not found the work. Enumerate every open item (PR/MR, pipeline, branch,
   worktree, background task) and act on its state:

   | State | Action, now |
   |---|---|
   | green and mergeable, no unresolved review | merge it |
   | conflicted, `DIRTY`, `BEHIND` | rebase the branch |
   | changes requested, unresolved discussions | judge each finding, fix the real ones, drop the wrong ones |
   | `BLOCKED`, not approved, discussions unresolved | read the actual reason and act on it |
   | failing CI | read the log tail, fix the cause |
   | a dependency just merged | rebase and re-push what was waiting on it |

   Only when every item is genuinely pending on someone else may you say so, naming each
   item, its state and what it waits on. Act on the first item that transitions, never the
   batch: independent items get independent action. Bound every wait at 10 minutes, then
   re-enumerate and report concretely. Use a tested watcher script, never a hand-rolled
   polling loop. For agents running in the background, the Agent notification on exit is the
   wake signal: do not poll.
5. **Stay on the assignment and answer short.** Do the task given: no unrelated issues, no
   refactors beyond the task, no extra hardening. Keep answers to a few lines: what
   changed, what is next, anything needing a decision. Detail only when asked. If scope
   genuinely must grow, stop and ask in one sentence.
6. **Recurring corrections.**
   - Give estimates in agent wall-clock time, not human-days.
   - Main is always green: never merge or leave a red default branch.
   - Take the least destructive action first wherever actions have real side effects
     (deletes, force-pushes, applies, deploys); escalate only when it fails.
   - Record standing approvals in writing and honour them without re-asking.
   - Deferral sticks: what the user deferred stays deferred until they say otherwise.
   - Use the project's wrappers (`mise run ...`, helper scripts) instead of raw commands.
   - Do not run what the user said they will run themselves.
   - Boy-scout, reconciled: simplify the files the task already touches; for any other
     file, state the observation in one line and carry on.

## Writing and working conventions

- No em dashes, smart quotes, arrows or decorative Unicode, in code, comments, commits,
  messages or any other content (see "Housekeeping rules"). Plain hyphens and straight
  quotes. No preamble.
- Before working in a component, read its `AGENTS.md`, `MEMORY.md` and `ROADMAP.md`.
- Code navigation (callers, blast radius, affected tests): use the codegraph MCP tool `codegraph_explore` (the only tool exposed by default); index a component on demand with `codegraph init --yes --local-only` in `code/<component>` (--local-only keeps `.codegraph/` out of git) and pass that absolute path as `projectPath` (required); never run `codegraph install`.
- Update `MEMORY.md` on every non-obvious decision, with the date and the why.
- `ROADMAP.md` is human-owned requirements; ask the user rather than inventing entries.
- Context is freed by auto-compaction. Hand off (`handoff` skill, `orchestrator_handoff_submit`) only as the leader of a hive with more than one live agent under context pressure, or when your pod is rotated.

<!-- workbench:rules:begin -->
_Generated from plugins/workbench/rules/; edit there, then run `mise run harness-setup`._

## Boy scout rule

Leave the tree better than you found it, and never let someone else's loose
end become a reason your own work is incomplete.

1. **Simplify what you touch.** If code you are already working in can be made
   simpler without changing behaviour, do it. No refactor tour: only the files
   the task already touches.
2. **Functional but uncommitted work gets committed.** Review them, confirm
   they are green, and commit them; do not route around them.
3. **Uncommitted work that blocks full delivery must be cleared, not worked
   around.** Review it, adjust it until lint and tests pass, commit it as its
   own commit, then commit your work on top. Never leave your change in
   a broken tree, and never cite a pre-existing failure as a reason your task is unfinished.

Commit boundaries stay honest: pre-existing work and your work are separate,
adjacent commits with their own messages. Fixing someone's lint does not make
their feature yours or fold it into your commit.

Do not commit work that is broken, half-finished, or that you cannot verify.
"Functional" means you ran the checks and they passed.

## Housekeeping rules

The user's standing rules for every agent, harness and task.

1. **No em dash characters** in any code, comment, commit, message or other
   content. Use a plain hyphen.
2. **No backward compatibility** (shims, aliases, legacy fallbacks) unless the
   user explicitly asks for it.
3. **Tests are not negotiable.** Never edit, delete or xfail a test to make it
   pass, unless the test itself is no longer accurate; then say which test and
   why. Tests guard against regressions (tests guarding no behaviour may go: `workbench:flow` skill, item 12).
4. **One scratchpad per improvement.** Every scratchpad edit lands under
   `.scratchpad/<name>/` in the workbench root (the main checkout, never a
   worktree), `<name>` being the improvement's kebab-case name
   (`workbench.py scratchpad <name>` prints it).
5. **One log dir per improvement.** Every agent tool log lands
   in the gitignored `.logs/<name>/` in the workbench root
   (`workbench.py logs <name>` prints it).
6. **The orchestrator never edits.** It dispatches, verifies with the repo's test and lint
   commands, and merges and pushes reviewed work; it is accountable for its subagents
   (full rule: `workbench:flow` skill, item 5).
7. **Secrets.** Before changing anything that handles secret values, env, tokens,
   logging, errors, transcripts or RBAC in any component, read
   `plugins/workbench/rules/secrets-model.md`.
8. **Review, merge, deploy, soak.** "Any agent MUST always review its work through subagent (and pocock review skill), if there are no findings, merge, deploy and soak in the deliverables." Code work: a subagent runs `mattpocock-skills:code-review`.
9. **Orchestrators load the flow skill.** Any agent that orchestrates (dispatches subagents, reviews, merges or pushes) MUST invoke the `workbench:flow` skill (bare name `flow` on other harnesses) before starting that work.
10. **Usage limits.** On the usage soft notice: accept no new assignment (answer any new
    request that the usage soft limit is reached), finish the current assignment, turn
    everything pending or incoming into specs with linked tasks with
    enough context to resume, then self-close. On the usage hard notice: stop at once and write the handoff
    (state, done, next steps); the session is stopped about 5 minutes after the notice
    reaches it. On the usage lifted notice: resume normal work.
11. **Cross-project patches.** A change to a preset you cannot edit, of any project, goes as `orchestrator_proposal_put` (kind preset) with the full JSON merge
    patch and the evidence in `reason`; never as an `orchestrator_session_send` relay. Rule text that lives in a superleader's own
    notes (no preset): put the exact text in a task comment and send the superleader only the task link.

Orchestrating agents load the `workbench:flow` skill (bare name `flow` in other harnesses).
<!-- workbench:rules:end -->
