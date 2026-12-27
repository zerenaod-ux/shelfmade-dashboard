"""BUILD STATION for Doodles (studio road plan Phase 1 step A, own lane; 2026-12-20 4:50 PM CT).

The Doodles build job calls THIS station, never the engine's files directly. Today the engine still lives in
doodles_engine/storybook (story writer, stills on Kaggle, picture check, render, pack); the station hands each step to it
unchanged. The next move (see doodles/HANDBOOK.md "Own lane: move plan") copies the engine into
systems/doodles/stations/build/storybook and only ENGINE below changes; the job does not change again.

  python build.py write <work>                       story + stills jobs (daily.py write)
  python build.py stills <jobs> <out> <kernel> <qmin> stills: Kaggle first, then the runner's CPU (stills_machine.py)
  python build.py fix <work> <stills> <id> <qmin>    remake stills that do not show their line (picture_fix.sh)
  python build.py render <story.json> <stills> <out.mp4>
  python build.py pack <work> <video>
  python build.py where                              print the engine folder (for tests and the handbook)
Exit code is the engine step's own exit code."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]                 # repo root (systems/doodles/stations/build/build.py)
import os
# OWN LANE step 2 (2026-12-20): the engine is copied to systems/doodles/stations/build/storybook. The live default stays the
# parked original until one real build from the copy passes; DOODLES_ENGINE=lane (workflow input engine=lane) tests the copy.
ENGINES = {'old': 'doodles_engine/storybook', 'lane': 'systems/doodles/stations/build/storybook'}
ENGINE = ENGINES.get(os.environ.get('DOODLES_ENGINE', ''), ENGINES['lane'])   # 2026-12-20 8:55 PM CT: lane is live (test build 50702606965 passed: 47.2 s, every step from the copy); old = parked original   # path from ROOT; the only line that changes when the engine moves

STEPS = {   # name: (how to run, engine file, number of arguments)
    'write':  ('python', 'daily.py', 1),
    # 2026-12-26: stills go through the machine chooser (Kaggle first, the runner's CPU second, same run). The old
    # Kaggle-only script is parked, not deleted: 'stills_old', or DOODLES_STILLS_MACHINE=old.
    'stills': ('python', 'stills_machine.py', 4),
    'stills_old': ('bash', 'kaggle_stills.sh', 4),
    'fix':    ('bash', 'picture_fix.sh', 4),
    'render': ('python', 'make.py', 3),
    'pack':   ('python', 'daily.py', 2),
}


def command(step, args):
    """The exact engine command for one step. Pure, tested."""
    how, f, n = STEPS[step]
    if len(args) != n: raise SystemExit('build.py %s needs %d arguments, got %d' % (step, n, len(args)))
    exe = sys.executable if how == 'python' else 'bash'
    head = [exe, '%s/%s' % (ENGINE, f)]
    if f == 'daily.py': head.append(step)                  # daily.py takes the sub-step name first
    return head + list(args)


def main(argv):
    if not argv or argv[0] not in list(STEPS) + ['where']: raise SystemExit(__doc__)
    if argv[0] == 'where': print(ROOT / ENGINE); return 0
    return subprocess.run(command(argv[0], argv[1:]), cwd=ROOT).returncode


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
