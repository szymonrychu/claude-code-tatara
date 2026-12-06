---
audience: leader
---

# Approvals

Only when the `orchestrator_approval_*` tools are available.

- A yes/no permission to act (merge, deploy, apply, delete) is asked by the session that will act, with
  `orchestrator_approval_ask` on its own task, one approval per action.
- Never ask it with `orchestrator_decision_ask`; non-chat sessions never ask it as a numbered line in a chat or project-room update (chat-bound sessions: see below).
- The verdict arrives as a chat notice `Approval D-<id> (T-<n>) GO|NO-GO|EXPIRED ...`. Before acting on GO, re-read the
  task with `orchestrator_task_get`. NO-GO or EXPIRED means do not act.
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
  sentence: no counts, no question summaries, no "reply yes". Approvals are answered only in the web UI (`/approvals`,
  `/approvals/<id>`); work updates are a bare list of links. The orchestrator refuses a send without a link or that asks a
  decision (`links_only`) and the agent rewrites.
- Separately from approvals, a superleader relays non-chat sessions' open questions (decisions) as web-UI links, and never relays another chat-bound session's. Before relaying each link it re-reads the item (`orchestrator_task_get` view open_decisions, or the approvals list) and relays only ones still unanswered; a chat-bound superleader relays no links.
