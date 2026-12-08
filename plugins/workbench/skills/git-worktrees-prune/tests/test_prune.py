import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import prune  # noqa: E402


def git(cwd, *args):
    r = subprocess.run(
        ["git", "-c", "protocol.file.allow=always", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def ident(repo):
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "T")


def commit_file(repo, name, text="x\n", msg="c"):
    (Path(repo) / name).write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)


def make_origin(path, branch="main"):
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", branch)
    ident(path)
    commit_file(path, "base.txt", msg="base")
    return path


def make_root(tmp, mod="repo1", branch="main"):
    origin = make_origin(tmp / f"origin-{mod.replace('/', '-')}", branch)
    root = tmp / "root"
    root.mkdir(exist_ok=True)
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", "main")
        ident(root)
    git(root, "submodule", "add", "-q", "-b", branch, str(origin), f"code/{mod}")
    git(root / f"code/{mod}", "config", "user.email", "t@example.com")
    git(root / f"code/{mod}", "config", "user.name", "T")
    git(root, "commit", "-q", "-m", "add submodule")
    return root, origin


@pytest.fixture
def env(tmp_path, monkeypatch):
    root, origin = make_root(tmp_path)
    monkeypatch.chdir(tmp_path)

    class E:
        pass

    e = E()
    e.root, e.origin, e.tmp = root, origin, tmp_path
    e.sub = root / "code/repo1"

    def wt(name, branch, base="origin/main"):
        p = root / ".worktrees" / name / "repo1"
        git(e.sub, "worktree", "add", "-q", "-b", branch, str(p), base)
        ident(p)
        return p

    def push_merge(p, how, fname="f.txt"):
        branch = git(p, "rev-parse", "--abbrev-ref", "HEAD")
        commit_file(p, fname, msg="work")
        git(p, "push", "-q", "origin", branch)
        if how == "merge":
            git(origin, "merge", "-q", "--no-ff", "-m", "merge", branch)
        else:
            git(origin, "merge", "-q", "--squash", branch)
            git(origin, "commit", "-q", "-m", "squashed")
            git(origin, "branch", "-q", "-D", branch)

    def run(capsys, *args, name=None, apply=False):
        argv = ["--root", str(root), *args]
        if name:
            argv += ["--name", name]
        if apply:
            argv.append("--apply")
        rc = prune.main(argv)
        return rc, capsys.readouterr().out

    e.wt, e.push_merge, e.run = wt, push_merge, run
    return e


def test_broken_dry_run(env, capsys):
    p = env.wt("b", "br")
    shutil.rmtree(env.root / ".git/modules/code/repo1/worktrees" / "repo1")
    rc, out = env.run(capsys)
    assert rc == 0
    assert "BROKEN b/repo1 gitdir missing: " in out
    assert p.exists() and p.parent.exists()
    assert (p / ".git").exists()


def test_broken_apply(env, capsys):
    p = env.wt("b", "br")
    shutil.rmtree(env.root / ".git/modules/code/repo1/worktrees" / "repo1")
    rc, out = env.run(capsys, apply=True)
    assert rc == 0
    assert "removed b/repo1" in out and "removed b/\n" in out
    assert not p.exists() and not p.parent.exists()


def test_fresh_branch_is_spent(env, capsys):
    p = env.wt("f", "fb")
    before = git(env.sub, "worktree", "list", "--porcelain")
    rc, out = env.run(capsys)
    assert "SPENT f/repo1 merged into origin/main" in out
    assert p.exists() and p.parent.exists()
    assert git(env.sub, "worktree", "list", "--porcelain") == before
    env.run(capsys, apply=True)
    assert not p.exists()
    assert str(p) not in git(env.sub, "worktree", "list")


def test_merged_clean_dry_run(env, capsys):
    p = env.wt("m", "mb")
    env.push_merge(p, "merge")
    git(env.sub, "fetch", "-q", "origin")
    before = git(env.sub, "worktree", "list", "--porcelain")
    rc, out = env.run(capsys)
    assert "SPENT m/repo1 merged into origin/main" in out
    assert p.exists() and p.parent.exists()
    assert git(env.sub, "worktree", "list", "--porcelain") == before


def test_merged_clean_apply(env, capsys):
    p = env.wt("m", "mb")
    env.push_merge(p, "merge")
    rc, out = env.run(capsys, apply=True)
    assert rc == 0 and "removed m/repo1" in out
    assert not p.exists()


def test_squash_merged_is_spent(env, capsys):
    p = env.wt("s", "sb")
    env.push_merge(p, "squash")
    rc, out = env.run(capsys)
    assert "SPENT s/repo1 content merged into origin/main (squash)" in out


def test_dirty_dry_run(env, capsys):
    p = env.wt("d", "db")
    (p / "new.txt").write_text("n\n")
    rc, out = env.run(capsys)
    assert "KEEP d/repo1 dirty (1 paths)" in out
    assert (p / "new.txt").exists()


def test_dirty_apply(env, capsys):
    p = env.wt("d", "db")
    (p / "new.txt").write_text("n\n")
    rc, out = env.run(capsys, apply=True)
    assert rc == 0 and "removed d/" not in out
    assert (p / "new.txt").exists()


def test_unpushed_dry_run(env, capsys):
    p = env.wt("u", "ub")
    commit_file(p, "u.txt")
    rc, out = env.run(capsys)
    assert "KEEP u/repo1 1 unpushed commits" in out


def test_unpushed_apply(env, capsys):
    p = env.wt("u", "ub")
    commit_file(p, "u.txt")
    rc, out = env.run(capsys, apply=True)
    assert p.exists() and "removed u/" not in out


def test_unmerged_pushed_is_keep(env, capsys):
    p = env.wt("p", "pb")
    commit_file(p, "p.txt")
    git(p, "push", "-q", "origin", "pb")
    rc, out = env.run(capsys)
    assert "KEEP p/repo1 unmerged, 1 commits beyond origin/main" in out


def test_clone_clean_merged_is_spent(env, capsys):
    c = env.root / ".worktrees/c/repo1"
    c.parent.mkdir(parents=True)
    git(env.tmp, "clone", "-q", str(env.origin), str(c))
    rc, out = env.run(capsys)
    assert "SPENT c/repo1 standalone clone, clean, all branches merged into origin/main" in out
    env.run(capsys, apply=True)
    assert not c.exists()


def test_clone_unpushed_branch_is_keep(env, capsys):
    c = env.root / ".worktrees/c/repo1"
    c.parent.mkdir(parents=True)
    git(env.tmp, "clone", "-q", str(env.origin), str(c))
    ident(c)
    git(c, "checkout", "-q", "-b", "side")
    commit_file(c, "s.txt")
    git(c, "checkout", "-q", "main")
    rc, out = env.run(capsys)
    assert "KEEP c/repo1 standalone clone: " in out
    env.run(capsys, apply=True)
    assert c.exists()


def test_clone_hosting_worktrees_is_keep(env, capsys):
    c = env.root / ".worktrees/c/repo1"
    c.parent.mkdir(parents=True)
    git(env.tmp, "clone", "-q", str(env.origin), str(c))
    ident(c)
    other = env.root / ".worktrees/h/repo1"
    git(c, "worktree", "add", "-q", "-b", "hb", str(other), "origin/main")
    rc, out = env.run(capsys, name="c")
    assert "KEEP c/repo1 standalone clone: " in out


def test_not_a_git_checkout_is_keep(env, capsys):
    d = env.root / ".worktrees/n/repo1"
    d.mkdir(parents=True)
    (d / "f").write_text("x")
    rc, out = env.run(capsys, apply=True)
    assert "KEEP n/repo1 not a git checkout" in out
    assert (d / "f").exists()


def test_cwd_inside_worktree_is_keep(env, capsys, monkeypatch):
    p = env.wt("w", "wb")
    monkeypatch.chdir(p)
    rc, out = env.run(capsys, apply=True)
    assert "KEEP w/repo1 contains the current directory" in out
    assert p.exists()


def test_name_filter(env, capsys):
    env.wt("a", "ab")
    env.wt("z", "zb")
    rc, out = env.run(capsys, name="a")
    assert "a/repo1" in out and "z/repo1" not in out


def test_name_without_match_exits_0(env, capsys):
    rc, out = env.run(capsys, name="nope")
    assert rc == 0
    assert out.strip().splitlines()[-1] == "summary: broken=0 spent=0 keep=0 removed=0 failed=0"


def test_empty_name_dir(env, capsys):
    d = env.root / ".worktrees/e"
    d.mkdir(parents=True)
    rc, out = env.run(capsys)
    assert "EMPTY e/ no worktrees" in out
    env.run(capsys, apply=True)
    assert not d.exists()


def test_default_branch_from_gitmodules(tmp_path, monkeypatch, capsys):
    root, origin = make_root(tmp_path, mod="code/repo2", branch="trunk")
    monkeypatch.chdir(tmp_path)
    sub = root / "code/code/repo2"
    p = root / ".worktrees/t/repo2"
    git(sub, "worktree", "add", "-q", "-b", "tb", str(p), "origin/trunk")
    assert prune.main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "SPENT t/repo2 merged into origin/trunk" in out


def test_root_flag_overrides_env(env, capsys, monkeypatch, tmp_path):
    other = tmp_path / "other"
    (other / ".worktrees/zzz").mkdir(parents=True)
    (other / ".claude").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(other))
    env.wt("mine", "mineb")
    rc, out = env.run(capsys)
    assert "mine/repo1" in out and "zzz" not in out


def test_summary_and_exit_code(env, capsys):
    b = env.wt("b", "br")
    env.wt("f", "fb")
    d = env.wt("k", "kb")
    (d / "dirty").write_text("x")
    gitdir = (b / ".git").read_text().split("gitdir: ", 1)[1].strip()
    shutil.rmtree(gitdir)
    rc, out = env.run(capsys)
    assert rc == 0
    assert out.strip().splitlines()[-1] == "summary: broken=1 spent=1 keep=1 removed=0 failed=0"


def test_apply_failure_exits_1(env, capsys):
    p = env.wt("l", "lb")
    git(env.sub, "worktree", "lock", str(p))
    rc, out = env.run(capsys, apply=True)
    assert rc == 1
    assert "FAILED l/repo1 " in out
    assert p.exists()


def test_symlinked_repo_entry_is_keep(env, capsys):
    p = env.wt("real", "rb")
    link = env.root / ".worktrees" / "lk" / "repo1"
    link.parent.mkdir()
    link.symlink_to(p, target_is_directory=True)
    rc, out = env.run(capsys, name="lk", apply=True)
    assert rc == 0
    assert "KEEP lk/repo1 symlink" in out
    assert link.is_symlink() and p.exists()
    assert (p / "base.txt").exists()
