---
name: handoff
description: >
  Write a handoff file so multi-day work resumes in a fresh session: state, what
  is done, next steps in order, gotchas and suggested skills, as references, with
  secrets redacted. Use when the user says "handoff", "hand this off", "I'm
  stopping for today", when the pod is about to be rotated, or as the leader of a hive with more than one live agent under context pressure.
---

# handoff

A handoff lives at `docs/handoffs/<YYYY-MM-DD>-<slug>.md` in the workbench root. The
directory is gitignored and survives reboots (the OS temp dir does not).

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/skills/handoff/scripts/handoff.py" new --slug <slug>
python3 "${CLAUDE_PLUGIN_ROOT}/skills/handoff/scripts/handoff.py" redact <path>
```

1. `new --slug <short-kebab-topic>` creates the file and prints its path. It refuses to
   overwrite an existing file: pick another slug, or edit the existing handoff.
2. Fill every section, in this order: **State** (where things stand now, branch, worktree),
   **Done**, **Next** (numbered, in the order to do them), **Gotchas** (traps, failed
   approaches, open questions), **Suggested skills** (the skills the next session should
   load).
3. Use references, not copies: file paths, commit SHAs, PR URLs, ticket ids. Never paste
   code, logs or document content that already lives somewhere.
4. Never write secrets. Run `redact <path>` before finishing anyway: it replaces the value
   of `NAME=value` / `NAME: value` lines whose name contains TOKEN, SECRET, PASSWORD,
   API_KEY or PRIVATE, bearer tokens and PEM private-key blocks with `<redacted>`.
5. Print the path as the last line of your answer. The next session resumes with
   `continue from <path>`.

## Calling orchestrator_handoff_submit

When the handoff goes to the orchestrator, the tool has two ops with different field sets.
Mixing them gives a tool error `invalid arguments: ... not taken by handoff_submit op '<op>'`
(raised client-side, not an HTTP 422; `<op>` is empty for a plain submit). Always send the content
first, then the handover, as two separate calls.

1. plain submit (`handover` omitted or false) takes `doing`, `done`, `in_flight`, `next`,
   `open_requests`, `results`, `gotchas`, `abandon`, plus `handled`, `to`, `epoch`
   (`epoch`, the current leader epoch, is required for a hive leader, else 422 epoch_required):
   `{"doing": "...", "done": ["..."], "next": ["first thing", "second"], "gotchas": ["..."], "epoch": 7}`
2. `handover=true` (hive leadership transfer) takes only `reason`, `epoch`, `to`, `handled`
   (`epoch`, the current leader epoch, is required for a hive leader):
   `{"handover": true, "reason": "context at limit", "epoch": 7, "to": "pod-1"}`

- On the tool error "invalid arguments: ... not taken by handoff_submit op '<op>'": drop the
  named fields and retry once. The retry-once rule does not apply to 409s (`not_leader`,
  `not_hive`, `stale_epoch`); `handover=true` is for hive leaders only.
  Never give up silently. If the retry also fails, write the handoff file with `handoff.py
  new` (above) and say so.
- `no_peers` is not an HTTP error of the submit call: it is an asynchronous reject reason
  of the handover request (no successor peer exists, e.g. the only peer shut down idle),
  and shows up later as a rejected-handover notice. Do not retry the handover. Make sure
  the state is stored as a plain submit (content fields); if that is refused too, write
  the file with `handoff.py new`.
