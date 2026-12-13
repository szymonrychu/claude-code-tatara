---
name: research-to-task-comment
description: Answer a research or root-cause question asked by another session or the user with parallel read-only research subagents, merge their capped reports into one task comment, send a short summary to the requester and self-close. Use when a session is started only to investigate a question tied to a task, not to change code.
---

# Research to task comment

The deliverable is one comment on the task, not a chat answer and not a file nobody reads.

## Steps

1. Find or create the task the question belongs to (`orchestrator_task_list`, then `orchestrator_task_get`). Search the project any-rag collection `mm-<project>` first (any-rag `search`, when the any-rag MCP tools exist): reuse what is already recorded.
2. Split the question into 2-4 independent lenses (for example code paths, logs and metrics, task and session history). Dispatch one read-only subagent per lens in one message, model sonnet, each with a word cap (400-700 words) and a report path `.scratchpad/<name>/<lens>.md`. Put this in every brief: Research and read-only subagents never run `kubectl get secret` with -o yaml, json, jsonpath or go-template, `kubectl describe secret`, or env/printenv dumps. List secret names only (`-o name` or `custom-columns=NAME:.metadata.name`). A printed value is a leak: rotate it and say so on the task. Each finding cites a file:line, record id, event id or query.
3. Read the report files, not the transcripts. Drop findings without a citation; mark disagreements as CONFLICT with both sides.
4. Write one task comment with `orchestrator_task_comment`: the answer in the first line, then findings with citations, the recommended next step, and open questions. Questions the user must answer go as `orchestrator_decision_ask` with a recommended option, not in the comment.
5. Record durable findings as any-rag documents in `mm-<project>` linked to the task (`ingest`, `set_meta` `ref.<t-n>`, `link`).
6. If a later hive will act on it, mirror the resume state in the same comment so the next hive reads it first.
7. Send the requester one short message with the `orchestrator_session_send` tool (answer line plus the comment link) and its `handled` ids, then `orchestrator_self_close`.

## Do not

- Do not change code in a research session; file a task or spec instead.
- Do not paste full subagent reports into the comment; summarise and cite.
