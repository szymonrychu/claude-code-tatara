# Housekeeping rules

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
