"""Geary Town Shorts cutter (2026-12-15): cuts vertical 1080x1920 Shorts out of a finished episode, so a Short costs no
extra rendering. Since 2026-12-15 the Shorts are the whole episode in one-minute parts (parts()). The middle of the
16:9 picture (a 4:3 crop, where the camera keeps Geary) fills the width; a soft blurred copy of the same picture fills
the space above and below. Sound fades in and out over 0.25 s and is set to -16 LUFS.
Usage: python kids_engine/shorts.py episode.mp4 timeline.json OUTDIR   -> OUTDIR/short1.mp4, short2.mp4 ..."""
import json, subprocess, sys
from pathlib import Path

MAX_SECONDS = 59.0


def parts(tl):
    """Owner 2026-12-15: one Short per minute of the episode, and together they are the WHOLE episode in order (a 3 minute
    episode = 3 Shorts, a 4 minute one = 4). Cuts land on the end of a line, the one nearest each minute mark, so no word
    is cut. Each part stays under 3 minutes (the YouTube Shorts limit)."""
    total = float(tl['seconds']); n = max(1, round(total / 60.))
    ends = [float(b['end']) for b in tl['beats'][:-1]]
    cuts = [0.]
    for k in range(1, n):
        c = min(ends, key=lambda e: abs(e - total * k / n))
        if c > cuts[-1] + 20: cuts.append(c)
    cuts.append(total)
    out = [('short%d' % (i + 1), round(cuts[i], 3), round(cuts[i + 1], 3)) for i in range(len(cuts) - 1)]
    assert all(t1 - t0 <= 179 for _, t0, t1 in out), out
    return out


def windows(tl):
    """[(name, t0, t1)]. Default: the whole episode in one-minute parts. An episode can still list hand-picked
    "shorts" windows with "shorts_mode": "pick"."""
    if tl.get('shorts_mode', 'parts') == 'parts': return parts(tl)
    B = {b['action']: b for b in tl['beats']}; out = []
    for k, (a, b) in enumerate(tl.get('shorts', [])):
        t0 = max(0., B[a]['start'] - .2); t1 = min(B[b]['end'], t0 + MAX_SECONDS, tl['seconds'])
        if t1 - t0 < 8: raise ValueError('short %d is too short (%.1f s)' % (k + 1, t1 - t0))
        out.append(('short%d' % (k + 1), round(t0, 3), round(t1, 3)))
    return out


def crop_x(tl, t0, t1):
    """ffmpeg x expression for the tall crop. Default: the middle. An episode may list "short_crop": {action: 0..1}, the
    centre of the tall window as a share of the frame width, per beat (2026-12-15, ep004: in the group shots Geary, Bea
    and Dot stand apart, so the crop follows whoever talks)."""
    try:
        ep = json.loads((Path(__file__).resolve().parent / 'episodes' / (tl.get('id', '') + '.json')).read_text())
        sc = ep.get('short_crop') or {}
    except (OSError, ValueError):
        sc = {}
    if not sc: return '(iw-ih*9/16)/2'
    segs = []
    for b in tl['beats']:
        a, e = max(float(b['start']), t0) - t0, min(float(b['end']), t1) - t0
        if e <= 0 or a >= t1 - t0: continue
        segs.append((e, float(sc.get(b['action'], .5))))
    expr = 'iw*%.3f-ih*9/32' % (segs[-1][1] if segs else .5)
    for e, f in reversed(segs[:-1]): expr = 'if(lt(t\\,%.3f)\\,iw*%.3f-ih*9/32\\,%s)' % (e, f, expr)
    return 'max(0\\,min(iw-ih*9/16\\,%s))' % expr


def cut(src, t0, t1, out, tl=None):
    d = t1 - t0
    # 2026-12-15: a real tall picture. The old cut put the wide frame inside a tall one with blur above and below, so
    # Geary was tiny on a phone. Now a tall window of the 3D frame is cropped (the middle, or per beat, see crop_x).
    vf = "[0:v]crop=ih*9/16:ih:%s:0,scale=1080:1920:flags=lanczos,format=yuv420p[v]" % (crop_x(tl, t0, t1) if tl else '(iw-ih*9/16)/2')
    af = 'afade=t=in:d=0.25,afade=t=out:st=%.3f:d=0.25,loudnorm=I=-16:TP=-1.5:LRA=11' % (d - .25)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '%.3f' % t0, '-t', '%.3f' % d, '-i', src, '-filter_complex', vf,
                    '-map', '[v]', '-map', '0:a', '-af', af, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19',
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)


def main(src, timeline, outdir):
    tl = json.loads(Path(timeline).read_text()); Path(outdir).mkdir(parents=True, exist_ok=True)
    for name, t0, t1 in windows(tl):
        o = str(Path(outdir) / (name + '.mp4')); cut(src, t0, t1, o, tl); print('SHORT', o, t0, t1)


if __name__ == '__main__':
    main(*sys.argv[1:4])
