#!/usr/bin/env python3
"""Tests for board.py: two clones and one shared remote, in a temporary folder."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "AGENT_NAME"},
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "PYTHONDONTWRITEBYTECODE": "1",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


def sh(cwd: Path, *args: str) -> str:
    return subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, check=True).stdout


def board(cwd: Path, *args: str, ok: bool = True) -> str:
    run = subprocess.run([sys.executable, "tools/board.py", *args], cwd=cwd, env=ENV, capture_output=True, text=True)
    assert (run.returncode == 0) == ok, f"{args}: {run.stdout}{run.stderr}"
    return run.stdout + run.stderr


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        hub, a, b = root / "hub.git", root / "a", root / "b"
        sh(root, "git", "init", "-q", "--bare", "-b", "main", str(hub))
        sh(root, "git", "init", "-q", "-b", "main", str(a))
        (a / "tools").mkdir()
        for name in ("board.py", "policy.py"):
            shutil.copy(HERE / name, a / "tools" / name)
        sh(a, "git", "add", "-A")
        sh(a, "git", "commit", "-qm", "start")

        me, other = ("--as", "antigravity@anna"), ("--as", "codex@bob")
        task = board(a, "new", "Check module 03", "--module", "03-mcp", *me).split()[1].rstrip(":")
        board(a, "claim", task, "--branch", "fix/03-mcp", *me)
        assert "already has task" in board(a, "claim", task, "--branch", "x", *other, ok=False)

        sh(a, "git", "remote", "add", "origin", str(hub))  # the board also works before there is a remote
        sh(a, "git", "push", "-q", "origin", "main")
        board(a, "say", task, "Is 1.5.1 the minimum?", "--to", "codex@bob", *me)
        sh(root, "git", "clone", "-q", str(hub), str(b))
        assert "Is 1.5.1 the minimum?" in board(b, "inbox", *other)
        board(b, "say", task, "Yes", "--to", "antigravity@anna", *other)
        assert "Nothing new" in board(b, "inbox", *other)
        inbox = board(a, "inbox", *me)
        assert "Yes" in inbox and "minimum" not in inbox

        second = board(b, "new", "Another 03 task", "--module", "03-mcp", *other).split()[1].rstrip(":")
        assert "is working on 03-mcp" in board(b, "claim", second, "--branch", "y", *other, ok=False)
        assert "not posted" in board(a, "say", task, "see api.lab.acme-corp.io", *me, ok=False)

        # an agent in a container saved a path that doesn't exist on this computer
        (a / ".git/board/.git").write_text("gitdir: /sessions/gone/.git/worktrees/board\n")
        (a / ".git/worktrees/board/gitdir").write_text("/sessions/gone/.git/board/.git\n")
        assert "Check module 03" in board(a, "list")

        board(a, "list")
        hub.rename(root / "gone")  # offline, then back
        assert "this computer only" in board(a, "say", second, "written offline", *me)
        (root / "gone").rename(hub)
        board(b, "say", second, "written online", *other)
        board(a, "handoff", task, "Done: 1-3. Left: 4.", "--to", "codex@bob", *me)
        shown = board(b, "show", second)
        assert "written offline" in shown and "written online" in shown
        assert "Left: 4." in board(b, "inbox", *other)
        assert sh(a, "git", "status", "--short") == "", "the board must not touch the working tree"
    print("board OK")


if __name__ == "__main__":
    main()
