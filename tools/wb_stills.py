"""ShelfMade whiteboard STILLS (2026-12-22, drawings round 4): the finished board of every room, without building a video.

Why: round 3 needed a 10 to 26 minute test build to look at 12 pictures. This renders the same frames in seconds from a
script.json (fake voice timings, the real renderer), so a person or the frame judge can look at what a viewer will see.
  python tools/wb_stills.py <script.json> <outdir>   ->  <outdir>/open.jpg (first picture drawn), room1.jpg, room2.jpg, ...
Nothing is posted or saved anywhere else. Needs the Noto Color Emoji font, like the build."""
import json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def stills(script, outdir, hook=None, creative=None):
    # the look of the real build (the workflow sets WB_HOOK_OPEN and WB_CREATIVE); both on when run by hand
    hook = (os.environ.get('WB_HOOK_OPEN', '1') == '1') if hook is None else hook
    creative = (os.environ.get('WB_CREATIVE', '1') == '1') if creative is None else creative
    os.environ['WB_FAKE_VOICE'] = '1'
    os.environ['WB_HOOK_OPEN'] = '1' if hook else '0'
    os.environ['WB_CREATIVE'] = '1' if creative else '0'
    sys.path.insert(0, str(ROOT))
    import cv2, wb_build, canvas_whiteboard
    out = Path(outdir); work = out / 'work'; work.mkdir(parents=True, exist_ok=True)
    wb_build.VOICE0 = 0.0 if hook else 1.0
    wb_build.GAP = 0.8
    timings, _ = wb_build.voice(script['panels'], work)
    spec = wb_build.make_spec(script, timings)
    canvas_whiteboard.configure(True, max((len(p.get('items', [])) for p in spec.get('panels', [])), default=6), hook=hook, creative=creative)
    r = canvas_whiteboard.Renderer(spec)
    marks = []
    first = min((it['t'] for p in spec['panels'] for it in p['items']), default=0.0)
    marks.append(('open', first + 2.6))
    for i, p in enumerate(spec['panels']):
        end = spec['panels'][i + 1]['start'] - wb_build.GAP - 0.05 if i + 1 < len(spec['panels']) else spec['duration'] - 1.6   # the last line just ended, the camera has not left
        marks.append(('room%d' % (i + 1), end))
    files = []
    t, step = 0.0, 1.0 / 6
    for name, at in marks:           # the renderer draws forward in time, so walk up to each mark
        while t < at:
            r.frame(t); t += step
        f = out / (name + '.jpg'); cv2.imwrite(str(f), r.frame(at), [cv2.IMWRITE_JPEG_QUALITY, 88]); files.append(str(f))
    return files


if __name__ == '__main__':
    print('\n'.join(stills(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2])))
