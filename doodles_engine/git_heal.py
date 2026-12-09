"""Repair a half-finished `git pull --rebase --autostash` (2026-12-09).

Doodles run 48305157164 lost its save: the pull's autostash could not be re-applied because the remote had changed
the same state files (held.json, series.json...), the repo stayed "unmerged", and every later commit failed.
heal() keeps THIS run's version of each conflicted file (the stashed local copy), clears the conflict markers from
the index and drops the leftover stash. Safe to call any time; it does nothing on a clean repo.
"""

import subprocess
import sys


def _git(*args, check=False):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check)


def conflicted() -> list[str]:
    out = _git("diff", "--name-only", "--diff-filter=U").stdout
    return [f for f in out.splitlines() if f.strip()]


def heal() -> list[str]:
    files = conflicted()
    if not files:
        return []
    for f in files:
        # During an autostash pop, "theirs" is the stashed local copy: this run's own state wins.
        if _git("checkout", "--theirs", "--", f).returncode != 0:
            _git("checkout", "--ours", "--", f)
        _git("add", "--", f)
    _git("reset", "-q")  # leave the files as normal local changes, not staged
    if _git("stash", "list").stdout.strip():
        _git("stash", "drop", "-q")
    print("git_heal: kept this run's version of", ", ".join(files))
    return files


if __name__ == "__main__":
    heal()
    sys.exit(0)
