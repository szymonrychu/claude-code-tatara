---
name: git-worktrees-prune
description: "Classify and remove spent or broken worktrees under .worktrees/<name>/<repo>. Use to prune, clean up or list leftover worktrees, after finishing a branch or on resume."
---

# git-worktrees-prune

Scans `<workbench root>/.worktrees/<name>/<repo>` and classifies each entry. Dry run by
default; `--apply` removes only BROKEN and SPENT entries. KEEP is never touched, only
reported.

## Classes

- **BROKEN**: the `.git` file is unparsable or its gitdir no longer exists.
- **SPENT**: clean, and `HEAD` is merged into `origin/<default branch>` (ancestor, or the
  merge result has the same tree, which catches squash merges). A standalone clone is SPENT
  only if it is clean, has no stashes, no extra linked worktrees and every local branch is
  merged.
- **KEEP**: everything else (dirty, unpushed commits, unmerged, not a git checkout, contains
  the current directory). The reason is printed. A name dir with no repos is `EMPTY` and is
  removed by `--apply`.

Caveats:

- A fresh clean worktree with no commits beyond the default branch is SPENT, so `--apply`
  removes a just-started tree (the branch ref survives).
- BROKEN dirs are deleted whole, with no dirty or untracked check. Read the BROKEN list
  before `--apply`.
- Ignored files in SPENT trees are deleted with the tree.
- The dry run is not fully read-only: it runs `git fetch origin` and `git merge-tree`
  writes objects.
- Symlinked repo entries under `<name>/` are KEEP and never touched.

The default branch is the `branch` of the submodule in `.gitmodules`, else
`origin/HEAD`, else `main`. Each repo is fetched once per run (no prune).

## Run

```
mise exec -- python3 ${CLAUDE_PLUGIN_ROOT}/skills/git-worktrees-prune/scripts/prune.py [--root DIR] [--name NAME] [--apply]
```

`--root` defaults to the detected workbench root. `--name` limits the scan to one
`.worktrees/<name>`; with no match it prints the summary and exits 0.

## Output and exit codes

One line per entry, sorted: `<CLASS> <name>/<repo> <reason>`. With `--apply`, then
`removed <name>/<repo>`, `removed <name>/` or `FAILED <name>/<repo> <git error>`. Last line:
`summary: broken=<n> spent=<n> keep=<n> removed=<n> failed=<n>`.

Exit 0 ok (KEEP does not fail the run), 1 a removal failed, 2 no workbench root or bad
arguments.

Run the dry run and read it before `--apply` on names you do not own.
