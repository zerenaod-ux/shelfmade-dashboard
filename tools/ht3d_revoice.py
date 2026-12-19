"""How It Ticks 3D: put the NEW narration on a film that is already rendered, without rendering it again.

Owner 2026-12-19: new permanent voice (Kokoro af_bella, faster, brighter, steady flow) and "they should need to
change" about the films already made in the old voice. A 3D film takes about an hour of free CPU to render and only
3 render a day, so re-rendering every finished film would take days. The picture does not need it: each beat of the
film is one stretch of video, and the new voice only changes how LONG each beat lasts. So this tool cuts the old
film at the old beat times and plays each beat a little faster or slower so it lasts exactly as long as the new line.
Sounds (ht3d_foley) are measured again from the retimed film by ht3d_mux, so they stay in step.

Usage: python tools/ht3d_revoice.py OLD_film.mp4 OLD_timeline.json NEW_timeline.json OUT_film.mp4 [OLD_motion.json OUT_motion.json]
Prints every beat's old length, new length and speed. Stops if any beat would play faster than 1.6x or slower than
0.6x: that is no longer the same motion, and that film needs a real render (or a script change) instead."""
import json, subprocess, sys
from pathlib import Path

FPS, LO, HI = 24, 0.6, 1.6


def retime_motion(src, dst, oe, ne, fps_new=24):
    """The per-part motion record (motion.json: one pose per frame) retimed the same way as the picture, so every part's
    own sound still lands on its own movement."""
    m = json.loads(Path(src).read_text()); fps = m['fps']; n_new = int(round(ne[-1] * fps_new))

    def old_time(t):
        for i in range(len(ne) - 1):
            if t <= ne[i + 1] or i == len(ne) - 2:
                u = (t - ne[i]) / max(ne[i + 1] - ne[i], 1e-9); return oe[i] + min(max(u, 0.), 1.) * (oe[i + 1] - oe[i])
    idx = [int(round(old_time(f / fps_new) * fps)) for f in range(n_new)]
    parts = {k: [v[min(max(i, 0), len(v) - 1)] for i in idx] for k, v in m['parts'].items() if v}
    Path(dst).write_text(json.dumps({**m, 'fps': fps_new, 'seconds': round(ne[-1], 3), 'parts': parts}))
    print('MOTION retimed: %d parts, %d frames' % (len(parts), n_new))


def main(film, old_tl, new_tl, out, motion_in=None, motion_out=None):
    old = json.loads(Path(old_tl).read_text())['beats']; new = json.loads(Path(new_tl).read_text())['beats']
    if [b['action'] for b in old] != [b['action'] for b in new]:
        raise SystemExit('beats differ between the old film and the new script: %s vs %s' % ([b['action'] for b in old], [b['action'] for b in new]))
    parts, labels, bad = [], [], []
    # each stretch runs from the film's start (first beat) or the beat's start to the next beat's start, so the short
    # lead-in before the first word and the gaps between beats are carried along and nothing drifts
    oe = [0.0] + [b['start'] for b in old[1:]] + [old[-1]['end']]; ne = [0.0] + [b['start'] for b in new[1:]] + [new[-1]['end']]
    for i, o in enumerate(old):
        od, nd = oe[i + 1] - oe[i], ne[i + 1] - ne[i]; speed = od / nd
        print('  %-14s old %5.2f s  new %5.2f s  plays at %.2fx' % (o['action'], od, nd, speed))
        if not LO <= speed <= HI: bad.append('%s %.2fx' % (o['action'], speed))
        parts.append('[0:v]trim=start=%.4f:end=%.4f,setpts=(PTS-STARTPTS)*%.6f,fps=%d[v%d]' % (oe[i], oe[i + 1], nd / od, FPS, i))
        labels.append('[v%d]' % i)
    if bad: raise SystemExit('too far from the original motion, not retimed: ' + ', '.join(bad))
    fc = ';'.join(parts) + ';' + ''.join(labels) + 'concat=n=%d:v=1:a=0[v]' % len(parts)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', film, '-filter_complex', fc, '-map', '[v]', '-an', '-c:v', 'libx264',
                    '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], check=True)
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout)
    want = new[-1]['end']
    print('RETIMED %.2f s (new voice %.2f s)' % (d, want))
    if abs(d - want) > 0.25: raise SystemExit('retimed film and new voice differ by %.2f s' % (d - want))
    if motion_in and Path(motion_in).is_file(): retime_motion(motion_in, motion_out, oe, ne)


if __name__ == '__main__':
    main(*sys.argv[1:])
