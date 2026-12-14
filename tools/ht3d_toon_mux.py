"""How It Ticks TOON captions (owner test 2026-12-14, style copied from a flat cartoon explainer Short):
- karaoke: one word at a time, big white rounded FredokaOne with a thick black outline at 72% height, timed by syllables
  inside each spoken line (Kokoro gives no word times);
- a smaller top caption with the whole sentence;
- keyword pop-ins (yellow, orange outline, soft glow) that scale in with a little overshoot, each with a whoosh and a pop;
- a big red X that pops over the wrong idea ("not ...").
Used by ht3d_mux.py when the topic script has "captions": "karaoke". Free: PIL, numpy, ffmpeg.
Usage: python tools/ht3d_toon_mux.py film.mp4 sound.wav timeline.json script.json out.mp4"""
import json, re, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = str(Path(__file__).with_name('fonts') / 'FredokaOne-Regular.ttf')
SR = 24000


def syllables(w):
    w = re.sub(r'[^a-z]', '', w.lower())
    if not w: return 1
    n = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and n > 1: n -= 1
    return max(1, n)


def word_times(beat):
    """Split the beat's spoken time over its words by syllables; punctuation adds a small pause."""
    words = beat['say'].split(); wts = []
    for w in words:
        wts.append(syllables(w) + .35)
        if w[-1] in ',;:': wts[-1] += .7
        elif w[-1] in '.!?': wts[-1] += 1.1
    t0, t1 = beat['start'], beat['voice_end']; k = (t1 - t0) / sum(wts); out, t = [], t0
    for w, x in zip(words, wts):
        out.append((w, t, t + x * k)); t += x * k
    return out


def keyword_png(word, path, size=150):
    while ImageFont.truetype(FONT, size).getlength(word) > 560: size -= 6   # fits the 720 px width with its glow
    f = ImageFont.truetype(FONT, size); pad = 60
    l, t, r, b = f.getbbox(word); W, H = r - l + 2 * pad, b - t + 2 * pad
    img = Image.new('RGBA', (W, H)); glow = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(glow)
    d.text((pad - l, pad - t), word, font=f, fill=(255, 200, 60, 255), stroke_width=22, stroke_fill=(255, 170, 30, 255))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.text((pad - l, pad - t), word, font=f, fill=(255, 226, 60, 255), stroke_width=12, stroke_fill=(232, 96, 18, 255))
    d.text((pad - l, pad - t), word, font=f, fill=(255, 232, 70, 255), stroke_width=0)
    img.save(path)


def red_x_png(path, s=420):
    img = Image.new('RGBA', (s, s)); d = ImageDraw.Draw(img); m = 50
    for w, c in ((86, (20, 10, 10, 255)), (62, (226, 30, 26, 255))):
        d.line((m, m, s - m, s - m), fill=c, width=w); d.line((s - m, m, m, s - m), fill=c, width=w)
    img.filter(ImageFilter.GaussianBlur(.6)).save(path)


def wrap(text, n=30):
    lines, cur = [], ''
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > n: lines.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return lines + [cur] if cur else lines


def pop_sounds(sound, times_pop, times_x, out):
    with wave.open(sound) as w:
        sr = w.getframerate(); ch = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    rng = np.random.default_rng(7)
    def put(i, s):
        i = max(0, i); j = min(len(x), i + len(s)); x[i:j] += s[:j - i]
    for T in times_pop:   # whoosh (rising filtered noise) then a bubbly pop
        n = int(.28 * sr); t = np.arange(n) / sr; nz = rng.standard_normal(n)
        k = 12; nz = np.convolve(nz, np.ones(k) / k, 'same') * np.sin(np.pi * t / t[-1]) ** 2
        put(int((T - .26) * sr), .35 * nz * np.sin(2 * np.pi * (300 + 1800 * t / t[-1]) * t) ** 2 * 2)
        n = int(.12 * sr); t = np.arange(n) / sr
        put(int(T * sr), .45 * np.exp(-t / .03) * np.sin(2 * np.pi * (500 + 900 * t / t[-1]) * t))
    for T in times_x:     # a low "nope" thunk plus a sharp hit
        n = int(.3 * sr); t = np.arange(n) / sr
        put(int(T * sr), .55 * np.exp(-t / .08) * np.sin(2 * np.pi * (150 - 60 * t / t[-1]) * t) + .25 * np.exp(-t / .01) * rng.standard_normal(n))
    x /= max(1., float(np.abs(x).max()) / .95)
    with wave.open(out, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype(np.int16).tobytes())


def main(film, sound, timeline, script, out):
    tl = json.loads(Path(timeline).read_text()); sp = json.loads(Path(script).read_text()); d = Path(tempfile.mkdtemp())
    filters, k = [], 0
    def text(s, a, b, y, size, bw):
        nonlocal k
        f = d / f't{k}.txt'; f.write_text(s); k += 1
        filters.append(f"drawtext=fontfile={FONT}:textfile={f}:fontcolor=white:fontsize={size}:borderw={bw}:bordercolor=black"
                       f":x=(w-text_w)/2:y={y}:enable='between(t,{a:.3f},{b:.3f})'")
    times = {}
    for b in tl['beats']:
        wt = word_times(b); times[b['action']] = wt
        for i, (w, a, e) in enumerate(wt):   # karaoke: one word at a time, held until the next word
            nxt = wt[i + 1][1] if i + 1 < len(wt) else b['voice_end'] + .25
            ww = w.strip(',.;:')
            text(ww, a, nxt - .01, 'h*0.72-text_h/2', 96 if len(ww) < 9 else 80, 9)
        lines = wrap(b['say']); y0 = 120
        for j, ln in enumerate(lines):
            text(ln, b['start'] - .05, b['voice_end'] + .2, y0 + 46 * j, 38, 4)
    def when(beat, word):
        for w, a, e in times.get(beat, []):
            if re.sub(r'\W', '', w.lower()).startswith(word.lower()): return a
        return times[beat][0][1] if beat in times else 0
    inputs, ov, pops, xs = [], [], [], []
    for kw in sp.get('keywords', []):
        T = when(kw['beat'], kw.get('at', kw['word'])); png = d / f"kw_{kw['word']}.png"; keyword_png(kw['word'], png)
        inputs.append(str(png)); ov.append((T, T + 2.2, 'H*0.33', True)); pops.append(T)
    for bx in sp.get('red_x', [{'beat': tl['beats'][0]['action'], 'at': 'not', 'for': 2.6}]):
        T = when(bx['beat'], bx['at']); png = d / f"x{len(xs)}.png"; red_x_png(png)
        inputs.append(str(png)); ov.append((T, T + bx.get('for', 2.6), 'H*0.45', False)); xs.append(T)
    snd = str(d / 'snd.wav'); pop_sounds(sound, pops, xs, snd)
    chain = '[0:v]' + ','.join(filters) + '[c0]'; last = 'c0'
    for i, (a, b, y, glow) in enumerate(ov):
        kexp = f"if(lt(t-{a:.3f},.12),0.3+7.1*(t-{a:.3f}),max(1,1.15-1.5*(t-{a:.3f}-.12)))"
        chain += (f";[{i + 1}:v]format=rgba,scale=w='trunc(iw*max(0.3,{kexp})/2)*2':h=-2:eval=frame,"
                  f"fade=out:st={b - .25:.3f}:d=0.25:alpha=1[p{i}];[{last}][p{i}]overlay=x=(W-w)/2:y={y}-h/2:eval=frame:"
                  f"enable='between(t,{a:.3f},{b:.3f})'[c{i + 1}]")
        last = f'c{i + 1}'
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', film]
    for p in inputs: cmd += ['-loop', '1', '-framerate', str(tl.get('fps', 24)), '-i', p]
    cmd += ['-i', snd, '-filter_complex', chain, '-map', f'[{last}]', '-map', f'{len(inputs) + 1}:a', '-c:v', 'libx264', '-preset',
            'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', out]
    subprocess.run(cmd, check=True)
    print('MUXED toon captions', out, 'keywords at', [round(p, 2) for p in pops], 'red X at', [round(x, 2) for x in xs])


if __name__ == '__main__':
    main(*sys.argv[1:6])
