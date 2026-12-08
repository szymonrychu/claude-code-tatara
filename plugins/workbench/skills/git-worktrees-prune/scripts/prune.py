#!/usr/bin/env python3
"""Classify and remove spent or broken worktrees under <root>/.worktrees/<name>/<repo>.

  prune.py [--root DIR] [--name NAME] [--apply]

Classes: BROKEN (gitdir gone), SPENT (clean and merged), KEEP (anything else).
Dry run by default; --apply removes BROKEN and SPENT entries only.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts" / "lib"))
import workbench  # noqa: E402

BROKEN, SPENT, KEEP, EMPTY = "BROKEN", "SPENT", "KEEP", "EMPTY"


@dataclass
class Entry:
    name: str
    repo: str | None
    path: Path
    cls: str
    reason: str
    kind: str  # linked | clone | other | empty
    common_dir: Path | None = None


def _git(
    args: list[str], cwd: Path | None = None, git_dir: Path | None = None
) -> subprocess.CompletedProcess:
    cmd = ["git"]
    if git_dir is not None:
        cmd.append(f"--git-dir={git_dir}")
    if cwd is not None:
        cmd += ["-C", str(cwd)]
    return subprocess.run(cmd + args, check=False, text=True, capture_output=True)


def _out(args: list[str], cwd: Path | None = None, git_dir: Path | None = None) -> str | None:
    r = _git(args, cwd, git_dir)
    return r.stdout.strip() if r.returncode == 0 else None


def default_branch(common_dir: Path, root: Path) -> str:
    modules = (root / ".git" / "modules").resolve()
    try:
        module = common_dir.resolve().relative_to(modules).as_posix()
    except ValueError:
        head = _out(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], git_dir=common_dir)
        if head and head.startswith("origin/"):
            return head[len("origin/") :]
        return "main"
    branch = _out(
        ["config", "-f", str(root / ".gitmodules"), "--get", f"submodule.{module}.branch"]
    )
    return branch or "main"


def merged_reason(cwd: Path, ref: str, base: str) -> str | None:
    if _git(["rev-parse", "--verify", "--quiet", base], cwd).returncode != 0:
        return None
    if _out(["rev-list", "--count", f"{base}..{ref}"], cwd) == "0":
        return f"merged into {base}"
    r = _git(["merge-tree", "--write-tree", base, ref], cwd)
    tree = _out(["rev-parse", f"{base}^{{tree}}"], cwd)
    if r.returncode == 0 and tree and r.stdout.splitlines()[:1] == [tree]:
        return f"content merged into {base} (squash)"
    return None


def _contains(path: Path, cwd: Path) -> bool:
    try:
        cwd.resolve().relative_to(path.resolve())
        return True
    except ValueError:
        return False


def _classify_linked(e: Path, fetched: set[Path], root: Path) -> tuple[str, str, Path | None]:
    text = (e / ".git").read_text(errors="replace")
    line = next((x for x in text.splitlines() if x.startswith("gitdir: ")), None)
    if line is None:
        return BROKEN, "bad .git file", None
    gitdir = Path(line[len("gitdir: ") :].strip())
    if not gitdir.is_absolute():
        gitdir = e / gitdir
    if not gitdir.exists():
        common = gitdir.parent.parent if gitdir.parent.name == "worktrees" else None
        return BROKEN, f"gitdir missing: {gitdir}", common
    cd = _out(["rev-parse", "--path-format=absolute", "--git-common-dir"], e)
    if not cd:
        return KEEP, "cannot resolve common dir", None
    common = Path(cd)
    base = f"origin/{_prepare(common, fetched, root)}"
    n = _out(["status", "--porcelain"], e)
    if n:
        return KEEP, f"dirty ({len(n.splitlines())} paths)", common
    if _git(["rev-parse", "--verify", "--quiet", base], e).returncode != 0:
        return KEEP, f"no {base}", common
    reason = merged_reason(e, "HEAD", base)
    if reason:
        return SPENT, reason, common
    unpushed = _out(["rev-list", "--count", "HEAD", "--not", "--remotes"], e) or "0"
    if int(unpushed) > 0:
        return KEEP, f"{unpushed} unpushed commits", common
    beyond = _out(["rev-list", "--count", f"{base}..HEAD"], e) or "0"
    return KEEP, f"unmerged, {beyond} commits beyond {base}", common


def _prepare(common: Path, fetched: set[Path], root: Path) -> str:
    if common not in fetched:
        fetched.add(common)
        _git(["fetch", "--quiet", "origin"], git_dir=common)
    return default_branch(common, root)


def _classify_clone(e: Path, fetched: set[Path], root: Path) -> tuple[str, str, Path]:
    common = e / ".git"
    base = f"origin/{_prepare(common, fetched, root)}"

    def keep(why: str) -> tuple[str, str, Path]:
        return KEEP, f"standalone clone: {why}", common

    if _out(["status", "--porcelain"], e):
        return keep("dirty")
    if _out(["stash", "list"], e):
        return keep("has stashes")
    wl = _out(["worktree", "list", "--porcelain"], e) or ""
    if sum(1 for x in wl.splitlines() if x.startswith("worktree ")) != 1:
        return keep("hosts linked worktrees")
    refs = _out(["for-each-ref", "--format=%(refname)", "refs/heads"], e) or ""
    for ref in refs.splitlines():
        if not merged_reason(e, ref, base):
            return keep(f"{ref[len('refs/heads/') :]} not merged into {base}")
    return SPENT, f"standalone clone, clean, all branches merged into {base}", common


def scan(root: Path, name: str | None, cwd: Path) -> list[Entry]:
    out: list[Entry] = []
    fetched: set[Path] = set()
    wdir = root / ".worktrees"
    if not wdir.is_dir():
        return out
    for nd in sorted(p for p in wdir.iterdir() if p.is_dir() and not p.is_symlink()):
        if name is not None and nd.name != name:
            continue
        repos = sorted(p for p in nd.iterdir() if p.is_dir() or p.is_symlink())
        if not repos:
            out.append(Entry(nd.name, None, nd, EMPTY, "no worktrees", "empty"))
            continue
        for e in repos:
            g = e / ".git"
            common: Path | None = None
            if e.is_symlink():
                cls, reason, kind = KEEP, "symlink", "other"
            elif _contains(e, cwd):
                cls, reason, kind = KEEP, "contains the current directory", "other"
            elif not g.exists() and not g.is_symlink():
                cls, reason, kind = KEEP, "not a git checkout", "other"
            elif g.is_file():
                kind = "linked"
                cls, reason, common = _classify_linked(e, fetched, root)
            else:
                kind = "clone"
                cls, reason, common = _classify_clone(e, fetched, root)
            out.append(Entry(nd.name, e.name, e, cls, reason, kind, common))
    return out


def _label(e: Entry) -> str:
    return f"{e.name}/{e.repo}" if e.repo else f"{e.name}/"


def apply(entries: list[Entry], root: Path) -> tuple[int, int]:
    removed = failed = 0
    prune_dirs: set[Path] = set()
    for e in entries:
        if e.cls not in (BROKEN, SPENT):
            continue
        if e.cls == SPENT and e.kind == "linked" and e.common_dir:
            r = _git(["worktree", "remove", str(e.path)], git_dir=e.common_dir)
            if r.returncode != 0:
                msg = (r.stderr.strip().splitlines() or ["git worktree remove failed"])[0]
                print(f"FAILED {_label(e)} {msg}")
                failed += 1
                continue
        else:
            try:
                shutil.rmtree(e.path)
            except OSError as exc:
                print(f"FAILED {_label(e)} {exc}")
                failed += 1
                continue
            if e.cls == BROKEN and e.common_dir and e.common_dir.exists():
                prune_dirs.add(e.common_dir)
        print(f"removed {_label(e)}")
        removed += 1
    for sub in sorted((root / "code").glob("*")):
        if (sub / ".git").exists():
            _git(["worktree", "prune"], sub)
    for cd in prune_dirs:
        _git(["worktree", "prune"], git_dir=cd)
    for nd in sorted({e.path if e.kind == "empty" else e.path.parent for e in entries}):
        if nd.is_dir() and not any(nd.iterdir()):
            os.rmdir(nd)
            print(f"removed {nd.name}/")
    return removed, failed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, help="workbench root (default: detected)")
    ap.add_argument("--name", help="only this <name> under .worktrees")
    ap.add_argument("--apply", action="store_true", help="remove BROKEN and SPENT entries")
    args = ap.parse_args(argv)

    if args.root:
        root = args.root.expanduser().resolve()
    else:
        found = workbench.find_root()
        if not found:
            print("error: no workbench root found (use --root)", file=sys.stderr)
            return 2
        root = found[0]

    entries = scan(root, args.name, Path.cwd())
    entries.sort(key=lambda e: (e.name, e.repo or ""))
    for e in entries:
        print(f"{e.cls} {_label(e)} {e.reason}")
    removed = failed = 0
    if args.apply:
        removed, failed = apply(entries, root)
    n = {c: sum(1 for e in entries if e.cls == c) for c in (BROKEN, SPENT, KEEP)}
    print(
        f"summary: broken={n[BROKEN]} spent={n[SPENT]} keep={n[KEEP]} "
        f"removed={removed} failed={failed}"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
