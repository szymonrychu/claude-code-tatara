# Dreaming spec layout: request.md and plan.md

Each night the leader of a project's dream run writes one spec per room with changes,
`dreaming-<room-slug>-<YYYY-MM-DD>`. The spec splits in two documents:

- `request.md` holds only the request and motivation: room, sessions and ranges read, previous
  spec, one short paragraph on why the spec exists (the problems seen, with citations) and the
  Watermark. No items.
- `plan.md` is the real plan: every item is a numbered step with its evidence, the ref it
  produced and an acceptance criterion, followed by a ```mermaid steps block whose nodes are the
  step ids. A plan.md that is only a mermaid block is wrong whenever there are items.

The run applies the Notes, Skills and any-rag map steps itself. It files each CONFLICT as a decision
(`decision_ask`) on the task `dreaming: <project-slug>` and each Prompt update as a proposal
(`proposal_put` on a preset of the project); the owner answers on the taskboard. Nothing is
handed to another session.

Rules for every step:

- One step per change. Never a full rewrite of the notes body.
- Every step has an id (`N1`, `S1`, `M1`, `P1`, `C1`, `X1` ...), an op, a target, before and
  after text (or the full skill body), and evidence: message or event id, session slug and
  timestamp, with the trust tier (user-stated, tool-observed, inferred).
- Every step records the ref it produced (task T-n, decision id, proposal id, volume saved), a
  status (applied, conflict or pending) and an Acceptance line: how to verify it is done.
- No evidence, no step. Earlier dream output is never evidence.
- When evidence disagrees, the step goes under CONFLICTs, not under its section.
- Plain ASCII; no secrets, tokens or personal data of people outside the room.

A room examined without items keeps a minimal spec: request.md with the Watermark, a one-line
research.md, and plan.md with a one-node mermaid block and the line "No items.".

Improvement specs (one per task the run files) carry the actual plan in plan.md (steps, files and
components touched, acceptance criteria, gate questions), the evidence in research.md, and in
request.md, if present, only the motivation.

## request.md template

```markdown
# Dreaming request: <room-slug> <YYYY-MM-DD>

Room: <room-slug> (<room_id>), preset <preset name> (<preset id>)
Sessions read: <slug> (<from> - <to>), ...
Previous spec: <dreaming-<room-slug>-<date> or none>

## Request and motivation

<One short paragraph: the problems seen in the room since the last watermark, with citations.
The items are in plan.md.>

## Watermark

- Room: <room-slug>
- Last processed: <session slug> event <id> at <timestamp>; history record <id> at <timestamp>
- Written: <timestamp of this run>
```

Write the Watermark section last, only after every subagent finished. A partial run leaves it
as the previous night's value and says "partial: <reason>".

## plan.md template

````markdown
# Dreaming plan: <room-slug> <YYYY-MM-DD>

## Notes

Section names follow the room memory rule: Preferences, Requests, Work in progress,
Provided information, Repeatable workflows.

### N1 add | update | remove
- Section: <section>
- Current item: "<exact current text>" (update and remove only)
- New item: "<exact new text>" (add and update only)
- Evidence: <session slug> event <id> <timestamp> (<tier>); ...
- Why: <one line>
- Ref: <chat_notes update result>
- Status: applied | conflict | pending (<reason>)
- Acceptance: <how to verify, e.g. chat_notes(op=get) shows the new item and not the old one>

## Skills

### S1 new | update | remove: <skill-name>
- Room: <room-slug>
- Description: <when to use it, at most 1024 characters>
- Evidence: <the 3 or more sessions where the workflow ran and worked, with ids>
- Why: <one line>
- Ref: <volume saved: volume name>
- Status: applied (edited in place at <project>/skills/<name>, saved with volume_save) | pending
- Acceptance: <e.g. the file exists in the volume after volume_save and loads after /reload-skills>
- Body (full text, at most 8000 characters):

    <skill body: the steps with their inputs>

## any-rag map

### M1 ingest | delete_document | link | unlink | set_meta
- Project: <project slug>, map: <map slug>
- Target: <document path in mm-<project> or new document topic>
- Change: <fields and values, or link from <document> to <document> with its relation>
- Evidence: <citations>
- Why: <one line>
- Ref: <document path or link id>
- Status: applied | pending (<reason>)
- Acceptance: <e.g. get_document returns the new fields>

## Prompt updates

### P1 <preset name> (<preset id>)
- Ref: <proposal id from proposal_put>
- Field: wrapper.system_append | start_prompt
- Before:

    <exact current lines>

- After:

    <exact new lines>

- Rationale: <the observed failures or successes this fixes>
- Evidence: <citations>
- Status: pending (proposal filed, owner answers on the taskboard)
- Acceptance: <the proposal exists with this before and after text>

## Tasks filed

### T1 <title> (methodology | tooling)
- Ref: T-<n>, spec <improvement spec name>
- Evidence: <citations>
- Status: applied
- Acceptance: <the task exists, is linked to its spec and carries its gate decisions>

## CONFLICTs

### C1 <short subject>
- Side A: "<claim>" (<citation>, <tier>)
- Side B: "<claim>" (<citation>, <tier>)
- Affects: <N/S/M/P step or current note text>
- Question for the owner: <one line, with the options>
- Ref: <decision id on the task dreaming: <project-slug>>
- Status: conflict
- Acceptance: <the decision is open and names both sides>

## Cleanup

### X1 discard | archive | drop: <target>
- Reason: <one line>
- Evidence: <citations>
- Status: applied | pending (<reason, e.g. refused: busy>)
- Acceptance: <the target is gone or in the new status>

## Pending carried over

Steps from earlier plan.md files still marked pending, repeated with their old ids.

- <old spec>/<step id>: <one line>, status pending, acceptance <criterion>

## Steps

```mermaid
flowchart TD
  N1 --> S1
  S1 --> M1
  M1 --> P1
```
````

The mermaid nodes are the step ids above, in the order the run applied them.
