"""Offline dry run of a How It Ticks scene made from parts (2026-12-27). No Blender, a few milliseconds.

    python3 tools/ht3d_dry_run.py <topic>            every problem of motion_modal/scenes/<topic>.scene.json; exit 1 if any
    python3 tools/ht3d_dry_run.py all                every scene file there is

Run it before ANY render of a compiled film and get 0 problems. What it checks: the docstring of
motion_modal/scenes/ht3d_parts.py. A topic without a scene file is a hand-written scene: nothing to check, exit 0.
"""
import glob, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'motion_modal', 'scenes'))
import ht3d_parts as P  # noqa: E402


def run(topic):
    if not os.path.isfile(P.scene_path(topic)):
        print('%s: hand-written scene, no scene file: nothing to check' % topic); return 0
    scene = P.load(topic); script = json.load(open(P.script_path(topic)))
    problems = P.check(scene, script, topic)
    if not problems:
        for line in P.plan(scene, script, topic)[1]: print('  SHOT ' + line)
    for line in problems: print('  PROBLEM: ' + line)
    print('DRY RUN %s: %d parts, %d beats, %d problems' % (topic, len(scene.get('parts', [])), len(scene.get('order', [])), len(problems)))
    return 1 if problems else 0


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'all'
    topics = [os.path.basename(f)[:-len('.scene.json')] for f in sorted(glob.glob(os.path.join(ROOT, 'motion_modal', 'scenes', '*.scene.json')))] if arg == 'all' else [arg]
    sys.exit(max([run(t) for t in topics] or [0]))
