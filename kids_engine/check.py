"""Kids channel checks before a video can reach the review app (2026-12-14).
Fails (exit 1) if: the length is off from the timeline by more than 1 s, the size is wrong, any sampled frame is almost
black or almost white, the loudness is outside -18..-13 LUFS, the true peak is above -1 dB, or sound starts later than 1.5 s.
Usage: python kids_engine/check.py video.mp4 EXPECTED_SECONDS WIDTHxHEIGHT [report.json]"""
import json, re, subprocess, sys


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]))


def loudness(path):
    err = subprocess.run(['ffmpeg', '-v', 'info', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', err); p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', err)
    return float(i[-1]) if i else None, float(p[-1]) if p else None


def frame_luma(path, t):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', path, '-frames:v', '1', '-vf', 'scale=64:-1,format=gray',
                          '-f', 'rawvideo', '-'], capture_output=True).stdout
    return sum(out) / max(len(out), 1)


def first_sound(path):
    err = subprocess.run(['ffmpeg', '-v', 'info', '-i', path, '-af', 'silencedetect=n=-45dB:d=0.3', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    m = re.search(r'silence_start: 0(\.0+)?\b.*?silence_end: ([\d.]+)', err, re.S)
    return float(m.group(2)) if m else 0.


def check(path, expected, size):
    m = probe(path); v = next(s for s in m['streams'] if s['codec_type'] == 'video'); dur = float(m['format']['duration'])
    w, h = (int(x) for x in size.split('x')); I, P = loudness(path); errors = []
    if abs(dur - expected) > 1.0: errors.append('length %.1f s, expected %.1f s' % (dur, expected))
    if (v['width'], v['height']) != (w, h): errors.append('size %dx%d, expected %s' % (v['width'], v['height'], size))
    lumas = [round(frame_luma(path, dur * k / 10), 1) for k in range(1, 10)]
    if any(l < 25 or l > 240 for l in lumas): errors.append('a frame is almost black or white: %s' % lumas)
    if I is None or not -18 <= I <= -13: errors.append('loudness %s LUFS (want -18..-13)' % I)
    if P is not None and P > -1.0: errors.append('true peak %.1f dB (want under -1)' % P)
    fs = first_sound(path)
    if fs > 1.5: errors.append('sound starts at %.1f s' % fs)
    return {'file': path, 'seconds': round(dur, 2), 'size': '%dx%d' % (v['width'], v['height']), 'lufs': I, 'peak': P,
            'frame_luma': lumas, 'first_sound': fs, 'ok': not errors, 'errors': errors}


if __name__ == '__main__':
    r = check(sys.argv[1], float(sys.argv[2]), sys.argv[3]); print(json.dumps(r, indent=1))
    if len(sys.argv) > 4: open(sys.argv[4], 'w').write(json.dumps(r, indent=1))
    sys.exit(0 if r['ok'] else 1)
