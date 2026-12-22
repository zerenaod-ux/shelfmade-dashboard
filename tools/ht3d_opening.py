"""OPENING RULE for How It Ticks (owner's yes, voice, 2026-12-22 5:21 PM CT). Runs inside every YouTube upload (tools/yt_ht.py).

Why: that day's pressure cooker opened on an empty dark set with no title: 20 views in about 5 hours. The sewing machine (1,103 views) and
the bike brake (1,024) show the whole machine, big, in frame 1 with a title. Four films only: a strong clue, not proof.
THE RULE: the machine is big and clear in the first frame, nothing blocks it, the title is on from the first frame.
HOW:
  check(film)   the detail (strong edges) in the first half second against the middle value of the whole film. Under EMPTY = nothing there yet.
  fix(film, out, plan)   the first LEN seconds of PICTURE are replaced by a clear shot from later in the same film with a slow push-in. The
                voice, the length and everything after it stay exactly as they were. No plan and an empty opening: the film's last shot is used
                (every film ends on the whole machine), so it also loops.
Plans per film: data/howitticks/openings.json {tag: {"from": seconds, "zoom": [start, end], "at": [x, y], "badge": "Title On Screen"}}.
A problem here never stops a post: the film then goes up as it is, and the log says so.
usage: python tools/ht3d_opening.py check FILM | fix TAG FILM OUT"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / 'data' / 'howitticks' / 'openings.json'
LEN = 1.8
EMPTY = 0.30      # measured on 17 films, Dec 22: empty starts gave 0.13, 0.13 and 0.19; the good sewing machine 0.39; the rest 0.38 to 1.42


def detail(img):
    import cv2, numpy as np
    g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(img, (180, 320)), cv2.COLOR_BGR2GRAY), (3, 3), 0)[60:]      # below the title
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    return float((np.hypot(gx, gy) > 40).mean())


def grab(film, times):
    import cv2
    c = cv2.VideoCapture(str(film)); out = []
    for t in times:
        c.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = c.read()
        if ok: out.append(f)
    c.release(); return out


def seconds(film):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(film)], capture_output=True, text=True).stdout or 0)


def check(film):
    """(ok, ratio). ratio = the weakest detail in the first half second over the middle value of the film."""
    d = seconds(film); first = [detail(f) for f in grab(film, (0.0, 0.25, 0.5))]
    rest = sorted(detail(f) for f in grab(film, [d * k / 13 for k in range(1, 13)]))
    if not first or not rest or not rest[len(rest) // 2]: return True, 1.0
    r = min(first) / rest[len(rest) // 2]
    return r >= EMPTY, round(r, 2)


def plan_for(tag):
    try: return json.loads(PLANS.read_text()).get(tag)
    except (OSError, ValueError): return None


def fix(film, out, plan):
    import cv2, numpy as np
    c = cv2.VideoCapture(str(film)); fps = c.get(cv2.CAP_PROP_FPS); W, H = int(c.get(3)), int(c.get(4)); d = seconds(film)
    n = int(round(LEN * fps)); a = plan.get('from', max(0, d - LEN - 0.3)); z0, z1 = plan.get('zoom', [1.0, 1.25]); ax, ay = plan.get('at', [.5, .5])
    c.set(cv2.CAP_PROP_POS_MSEC, a * 1000); clip = []
    for _ in range(n):
        ok, f = c.read()
        if not ok: break
        clip.append(f)
    if len(clip) < n: raise RuntimeError('the shot at %.1f s is too short' % a)
    ov = None
    if plan.get('badge'):
        sys.path.insert(0, str(ROOT / 'tools')); import ht3d_badge
        p = str(Path(tempfile.mkdtemp()) / 'b.png'); ht3d_badge.badge(plan['badge'], p, W); ov = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', repr(fps), '-i', '-', '-i', str(film),
                           '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
    c.set(cv2.CAP_PROP_POS_FRAMES, 0); i = 0
    while True:
        ok, f = c.read()
        if not ok: break
        if i < n:
            u = i / max(1, n - 1); z = z0 + (z1 - z0) * u * u * (3 - 2 * u); w, h = W / z, H / z
            x = min(max(ax * W - w / 2, 0), W - w); y = min(max(ay * H - h / 2, 0), H - h)
            f = cv2.warpAffine(clip[i], np.float32([[z, 0, -z * x], [0, z, -z * y]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if ov is not None:
            r = f[70:70 + ov.shape[0]]; al = ov[:, :, 3:].astype(np.float32) / 255; r[:] = (r * (1 - al) + ov[:, :, :3] * al).astype(np.uint8)
        ff.stdin.write(f.tobytes()); i += 1
    ff.stdin.close(); ff.wait(); c.release()
    if ff.returncode or abs(seconds(out) - d) > 0.2: raise RuntimeError('the fixed film came out wrong (%.1f s, was %.1f s)' % (seconds(out), d))
    return out


def ready(film, tag=None):
    """The file to upload: fixed when it needs it, else the same file. Never raises."""
    try:
        plan = plan_for(tag); ok, r = check(film)
        if ok and not plan: print('   OPENING ok (first half second has %.0f%% of the film\'s usual detail)' % (100 * r)); return film
        out = Path(film).with_name('opening-' + Path(film).name); fix(film, out, plan or {}); ok2, r2 = check(out)
        print('   OPENING FIXED: %s, detail %.0f%% -> %.0f%%' % ('planned shot' if plan else 'empty start, last shot used', 100 * r, 100 * r2))
        return out if ok2 or plan else film
    except Exception as e:
        print('   OPENING not changed:', str(e)[:160]); return film


if __name__ == '__main__':
    if sys.argv[1] == 'check': print(*check(sys.argv[2]))
    else: fix(sys.argv[3], sys.argv[4], plan_for(sys.argv[2]) or {}); print(check(sys.argv[4]))
