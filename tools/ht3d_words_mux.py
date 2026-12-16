"""How It Ticks build-style captions (owner yes 2026-12-15, storytelling copied from the codebruh reference, our 3D look kept):
- one word at a time, big white FredokaOne with a thick black outline, centered low (72% height);
- timed by syllables inside each SPOKEN SENTENCE (tools/ht3d_voice.py voices a "build" script sentence by sentence and stores
  each sentence's real start/end in beat["sents"]), so the words never drift more than one sentence;
- the part names (script "keywords") show in yellow, so the viewer learns the name;
- the title shows small at the top for the first 2.6 s.
Used by ht3d_mux.py when the topic script has "captions": "words". Free: ffmpeg drawtext only.
Usage: python tools/ht3d_words_mux.py film.mp4 sound.wav timeline.json script.json out.mp4"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

FONT = str(Path(__file__).with_name('fonts') / 'FredokaOne-Regular.ttf')


def syllables(w):
    w = re.sub(r'[^a-z]', '', w.lower())
    if not w: return 1
    n = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and n > 1: n -= 1
    return max(1, n)


def sentence_words(s):
    """(word, start, end) for one spoken sentence: its real time split by syllables; commas add a small pause."""
    words = s['say'].split(); wts = []
    for w in words:
        wts.append(syllables(w) + .3 + (.6 if w[-1] in ',;:' else 0))
    k = (s['end'] - s['start']) / sum(wts); t, out = s['start'], []
    for w, x in zip(words, wts):
        out.append((w, t, t + x * k)); t += x * k
    return out


def norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())


def main(film, sound, timeline, script, out):
    tl = json.loads(Path(timeline).read_text()); sp = json.loads(Path(script).read_text()); d = Path(tempfile.mkdtemp())
    filters, k, count = [], 0, 0
    def text(s, a, b, y, size, bw, col='white'):
        nonlocal k
        f = d / f't{k}.txt'; f.write_text(s); k += 1
        filters.append(f"drawtext=fontfile={FONT}:textfile={f}:fontcolor={col}:fontsize={size}:borderw={bw}:bordercolor=black"
                       f":x=(w-text_w)/2:y={y}:enable='between(t,{a:.3f},{b:.3f})'")
    kws = {}
    for kw in sp.get('keywords', []): kws.setdefault(kw['beat'], []).append([norm(x) for x in kw['word'].split()])
    if sp.get('title'):
        lines = []
        for part in re.split(r'(?<=[.!?])\s+', sp['title']):     # one sentence per line, long ones wrapped
            cur = ''
            for w in part.split():
                if len(cur) + len(w) > 32 and cur: lines.append(cur); cur = w
                else: cur = (cur + ' ' + w).strip()
            lines.append(cur)
        for j, ln in enumerate(lines): text(ln, 0, 2.6, 110 + 52 * j, 44, 5)
    for b in tl['beats']:
        sents = b.get('sents') or [{'say': b['say'], 'start': b['start'], 'end': b.get('voice_end', b['end'])}]
        for s in sents:
            wt = sentence_words(s); toks = [norm(w) for w, _, _ in wt]; yellow = set()
            for ph in kws.get(b['action'], []):
                for i in range(len(toks) - len(ph) + 1):
                    if toks[i:i + len(ph)] == ph: yellow.update(range(i, i + len(ph)))
            for i, (w, a, e) in enumerate(wt):
                nxt = wt[i + 1][1] if i + 1 < len(wt) else s['end'] + .15
                ww = w.strip(',.;:!?"')
                size = 104 if len(ww) < 8 else max(64, int(104 * 8 / len(ww)))
                text(ww, a, nxt - .01, 'h*0.72-text_h/2', size, 10, '0xFFD21E' if i in yellow else 'white'); count += 1
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', film, '-i', sound, '-filter_complex', '[0:v]' + ','.join(filters) + '[v]',
           '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '160k', '-shortest', out]
    subprocess.run(cmd, check=True)
    print('MUXED word captions', out, 'words', count)


if __name__ == '__main__':
    main(*sys.argv[1:6])
