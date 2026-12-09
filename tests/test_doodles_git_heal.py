"""2026-12-09: a failed autostash must not leave the repo stuck (Doodles run 48305157164)."""
import os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "doodles_engine"))
import git_heal


def sh(cmd, cwd):
    subprocess.run(cmd, cwd=cwd, shell=True, check=True, capture_output=True)


def test_heal_keeps_this_runs_state_and_clears_the_conflict():
    with tempfile.TemporaryDirectory() as t:
        sh("git init -q --bare o && git clone -q o r && git clone -q o r2", t)
        for d in ("r", "r2"):
            sh("git config user.email t@t && git config user.name t", os.path.join(t, d))
        r, r2 = os.path.join(t, "r"), os.path.join(t, "r2")
        sh("echo 1 > held.json && git add . && git commit -qm i && git push -q origin HEAD", r)
        sh("git pull -q origin HEAD 2>/dev/null || git pull -q; echo 2 > held.json && git commit -qam x && git push -q origin HEAD", r2)
        sh("echo 3 > held.json", r)
        subprocess.run("git pull --rebase --autostash -q origin HEAD", cwd=r, shell=True, capture_output=True)
        cwd = os.getcwd(); os.chdir(r)
        try:
            assert git_heal.conflicted() == ["held.json"]
            assert git_heal.heal() == ["held.json"]
            assert git_heal.conflicted() == []
        finally:
            os.chdir(cwd)
        assert Path(r, "held.json").read_text().strip() == "3"


def test_heal_is_a_no_op_on_a_clean_repo():
    with tempfile.TemporaryDirectory() as t:
        sh("git init -q", t)
        cwd = os.getcwd(); os.chdir(t)
        try:
            assert git_heal.heal() == []
        finally:
            os.chdir(cwd)
