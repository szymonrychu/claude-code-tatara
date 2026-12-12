---
audience: leader
---

# Approvals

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
- A change to a preset you cannot edit, of any project, goes as `orchestrator_proposal_put` (kind preset) with the full JSON merge
  patch and the evidence in `reason`; never as an `orchestrator_session_send` relay. Rule text that lives in a superleader's own
  notes (no preset): put the exact text in a task comment and send the superleader only the task link.
