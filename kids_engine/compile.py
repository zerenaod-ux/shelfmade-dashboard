"""Geary Town weekly compilation builder (2026-12-15): joins finished episodes into one longer video (the plan's weekly
"Geary Town Collection"), with YouTube chapter lines for the description. Needs at least 2 episodes.
Usage: python kids_engine/compile.py OUT.mp4 ep1.mp4:ep1_timeline.json ep2.mp4:ep2_timeline.json ...
Writes OUT.mp4 and OUT.chapters.txt ("0:00 Geary and the Five Balloons" ...)."""
import json, subprocess, sys, tempfile
from pathlib import Path


def stamp(s):
    s = int(s); h, m = divmod(s, 3600); m, sec = divmod(m, 60)
    return '%d:%02d:%02d' % (h, m, sec) if h else '%d:%02d' % (m, sec)


def chapters(items):
    """items: [(title, seconds)] -> chapter lines. YouTube needs the first at 0:00 and each chapter at least 10 s."""
    t, out = 0., []
    for title, secs in items:
        if secs < 10: raise ValueError('chapter %r is under 10 s' % title)
        out.append('%s %s' % (stamp(t), title)); t += secs
    return out


def main(out, *pairs):
    if len(pairs) < 2: raise SystemExit('need at least 2 episodes')
    items, lst = [], Path(tempfile.mkdtemp()) / 'list.txt'
    for p in pairs:
        mp4, tl = p.split(':', 1); t = json.loads(Path(tl).read_text())
        secs = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4]))
        items.append((t['title'], secs))
    lst.write_text(''.join("file '%s'\n" % Path(p.split(':', 1)[0]).resolve() for p in pairs))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c:v', 'libx264', '-preset',
                    'veryfast', '-crf', '19', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k',
                    '-movflags', '+faststart', out], check=True)
    Path(out).with_suffix('.chapters.txt').write_text('\n'.join(chapters(items)) + '\n')
    print('COMPILED', out, len(items), 'episodes')


if __name__ == '__main__':
    main(*sys.argv[1:])
