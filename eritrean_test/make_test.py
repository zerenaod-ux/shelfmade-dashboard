"""Eritrean Doodles test clip (owner idea, Dec 11 2026).
Two original Eritrean characters, Selam and Dawit, at a home coffee ceremony, speaking Tigrinya.
Voice: Meta MMS Tigrinya TTS (facebook/mms-tts-tir, CC-BY-NC-4.0: test only, not for a monetized channel).
Picture: flat 2D drawing with Pillow; the speaker's mouth follows the loudness of the voice, both blink,
heads bob, incense and coffee steam rise. Output: test.mp4 (1080x1920) plus preview frames."""
import json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
W, H, FPS, SS = 1080, 1920, 24, 2          # SS: draw at 2x, then shrink for smooth edges
SR = 16000

# ---------- 1. voice ----------
def synth(lines):
    import torch
    from transformers import VitsModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained('facebook/mms-tts-tir')
    model = VitsModel.from_pretrained('facebook/mms-tts-tir')
    print('tokenizer uses uroman:', getattr(tok, 'is_uroman', None), flush=True)
    clips = []
    for i, ln in enumerate(lines):
        text = ln['text']
        if getattr(tok, 'is_uroman', False):
            import uroman as ur
            text = ur.Uroman().romanize_string(text)
        torch.manual_seed(7 + i)
        with torch.no_grad():
            wav = model(**tok(text, return_tensors='pt')).waveform[0].numpy()
        raw = OUT / f'raw_{i}.wav'; write_wav(raw, wav, model.config.sampling_rate)
        fin = OUT / f'line_{i}.wav'
        # Same model voice for both; Selam is pitched up and Dawit down so they sound like two people.
        k = 1.16 if ln['who'] == 'selam' else 0.93
        sr = model.config.sampling_rate
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af',
                        f'asetrate={int(sr*k)},aresample={SR},atempo={1/k:.5f},loudnorm=I=-16:TP=-1.5',
                        '-ac', '1', '-ar', str(SR), str(fin)], check=True)
        clips.append(read_wav(fin))
        print('line', i, ln['who'], round(len(clips[-1]) / SR, 2), 's', flush=True)
    return clips

def write_wav(p, x, sr):
    x = np.clip(x / (np.abs(x).max() + 1e-9) * 0.9, -1, 1)
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype('<i2').tobytes())

def read_wav(p):
    with wave.open(str(p), 'rb') as w:
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32767

# ---------- 2. timeline ----------
def timeline(lines, clips):
    t, segs, audio = 0.7, [], [np.zeros(int(0.7 * SR), np.float32)]
    for ln, c in zip(lines, clips):
        segs.append((t, t + len(c) / SR, ln['who'], c))
        audio += [c, np.zeros(int(0.45 * SR), np.float32)]; t += len(c) / SR + 0.45
    audio.append(np.zeros(int(0.9 * SR), np.float32))
    a = np.concatenate(audio); write_wav(OUT / 'dialogue.wav', a, SR)
    return segs, len(a) / SR

def mouth(segs, who, t):
    for a, b, w, c in segs:
        if w == who and a <= t < b:
            i = int((t - a) * SR); win = c[max(0, i - 400): i + 400]
            return float(min(1.0, np.sqrt(np.mean(win ** 2)) * 6.0)) if len(win) else 0.0
    return 0.0

def speaking(segs, t):
    for a, b, w, _ in segs:
        if a - .15 <= t < b + .15: return w
    return None

# ---------- 3. drawing ----------
S = lambda v: int(v * SS)
def ell(d, cx, cy, rx, ry, fill, outline=None, w=0):
    d.ellipse([S(cx - rx), S(cy - ry), S(cx + rx), S(cy + ry)], fill=fill, outline=outline, width=S(w) if w else 0)
def rect(d, x0, y0, x1, y1, fill, r=0):
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(r), fill=fill)
def poly(d, pts, fill):
    d.polygon([(S(x), S(y)) for x, y in pts], fill=fill)
def line(d, pts, fill, w):
    d.line([(S(x), S(y)) for x, y in pts], fill=fill, width=S(w), joint='curve')

WALL = (226, 196, 150); FLOOR = (176, 120, 72); MAT = (214, 176, 96)
INK = (40, 26, 20)

def background():
    im = Image.new('RGB', (S(W), S(H)), WALL); d = ImageDraw.Draw(im)
    for k in range(12):                                   # soft warm wall gradient
        rect(d, 0, k * 90, W, k * 90 + 90, tuple(int(c * (1.04 - k * .012)) for c in WALL))
    rect(d, 120, 260, 520, 760, (150, 196, 226), 18)      # window with a palm, like an Asmara street
    line(d, [(320, 760), (330, 520), (318, 400)], (110, 80, 50), 14)
    for a in range(0, 360, 45):
        r = math.radians(a); line(d, [(318, 400), (318 + 120 * math.cos(r), 400 + 60 * math.sin(r) + 30)], (60, 130, 70), 12)
    rect(d, 112, 252, 528, 268, (240, 236, 226)); rect(d, 112, 752, 528, 768, (240, 236, 226))
    rect(d, 312, 260, 328, 760, (240, 236, 226))
    rect(d, 0, 1260, W, H, FLOOR)
    poly(d, [(80, 1340), (1000, 1340), (1060, 1700), (20, 1700)], MAT)          # straw mat
    for k in range(9): line(d, [(60 + k * 115, 1340), (40 + k * 125, 1700)], (190, 150, 80), 4)
    return im

def foreground():
    im = Image.new('RGBA', (S(W), S(H)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # coffee ceremony: low table, cups, clay jebena on a small charcoal stove
    rect(d, 640, 1560, 980, 1610, (120, 80, 50), 12)
    for k in range(5): ell(d, 690 + k * 62, 1546, 20, 14, (250, 250, 245), INK, 2)
    ell(d, 540, 1560, 70, 30, (60, 60, 64)); rect(d, 485, 1500, 595, 1560, (80, 80, 86), 10)
    ell(d, 540, 1440, 58, 62, (40, 30, 26)); rect(d, 528, 1340, 552, 1400, (40, 30, 26), 6)
    line(d, [(580, 1420), (620, 1400), (635, 1380)], (40, 30, 26), 12)          # jebena spout
    ell(d, 540, 1325, 20, 10, (220, 200, 160))                                  # straw stopper
    return im

def netsela_woman(d, cx, cy, t, m, blink, speak):
    bob = math.sin(t * 2.1) * 4 + (6 * math.sin(t * 9) if speak else 0)
    cy = cy + bob
    SKIN = (141, 85, 50); HAIR = (24, 18, 16)
    # body in a white dress (zuria) with a coloured tilet border
    poly(d, [(cx - 170, cy + 230), (cx + 170, cy + 230), (cx + 230, cy + 760), (cx - 230, cy + 760)], (248, 246, 240))
    rect(d, cx - 228, cy + 700, cx + 228, cy + 735, (40, 140, 90)); rect(d, cx - 228, cy + 735, cx + 228, cy + 748, (230, 180, 40))
    rect(d, cx - 40, cy + 120, cx + 40, cy + 240, SKIN, 20)                     # neck
    # netsela shawl over the head and shoulders
    poly(d, [(cx - 175, cy - 40), (cx + 175, cy - 40), (cx + 250, cy + 330), (cx - 250, cy + 330)], (252, 252, 248))
    rect(d, cx - 250, cy + 300, cx + 250, cy + 330, (200, 60, 70))
    ell(d, cx, cy - 40, 178, 175, (252, 252, 248))
    ell(d, cx, cy + 20, 130, 150, SKIN)                                          # face
    for k in range(-4, 5):                                                       # braids (shuruba) at the hairline
        line(d, [(cx + k * 26, cy - 125), (cx + k * 28, cy - 95)], HAIR, 10)
    ell(d, cx - 132, cy + 40, 10, 10, (230, 180, 40)); ell(d, cx + 132, cy + 40, 10, 10, (230, 180, 40))  # gold earrings
    eyes(d, cx, cy, blink)
    line(d, [(cx - 8, cy + 30), (cx - 14, cy + 70), (cx + 6, cy + 74)], (110, 64, 38), 5)            # nose
    mouth_shape(d, cx, cy + 110, m, (150, 50, 50))
    ell(d, cx - 80, cy + 80, 18, 10, (176, 100, 70)); ell(d, cx + 80, cy + 80, 18, 10, (176, 100, 70))

def man(d, cx, cy, t, m, blink, speak):
    bob = math.sin(t * 1.8 + 1) * 4 + (6 * math.sin(t * 9 + .5) if speak else 0)
    cy = cy + bob
    SKIN = (112, 70, 42); HAIR = (20, 16, 14)
    poly(d, [(cx - 200, cy + 240), (cx + 200, cy + 240), (cx + 240, cy + 760), (cx - 240, cy + 760)], (120, 96, 70))   # jacket
    poly(d, [(cx - 70, cy + 240), (cx + 70, cy + 240), (cx, cy + 420)], (245, 245, 240))                               # shirt
    rect(d, cx - 45, cy + 130, cx + 45, cy + 250, SKIN, 20)
    ell(d, cx, cy - 55, 142, 105, HAIR)   # short hair (drawn first, the face sits over it)
    ell(d, cx, cy + 20, 135, 155, SKIN)
    poly(d, [(cx - 120, cy + 60), (cx + 120, cy + 60), (cx + 80, cy + 175), (cx - 80, cy + 175)], (34, 26, 22))  # beard
    eyes(d, cx, cy, blink)
    line(d, [(cx - 8, cy + 30), (cx - 14, cy + 72), (cx + 8, cy + 76)], (84, 50, 30), 5)
    mouth_shape(d, cx, cy + 112, m, (120, 50, 46))

def eyes(d, cx, cy, blink):
    for sx in (-50, 50):
        if blink:
            line(d, [(cx + sx - 22, cy - 5), (cx + sx + 22, cy - 5)], INK, 6)
        else:
            ell(d, cx + sx, cy - 5, 24, 18, (255, 255, 255)); ell(d, cx + sx, cy - 3, 11, 12, INK)
            ell(d, cx + sx + 4, cy - 7, 3, 3, (255, 255, 255))
        line(d, [(cx + sx - 28, cy - 40), (cx + sx + 26, cy - 44)], INK, 8)        # eyebrow

def mouth_shape(d, cx, cy, m, lip):
    open_ = 4 + 34 * m
    ell(d, cx, cy, 38 + 6 * m, open_ / 2 + 4, lip)
    if m > .08: ell(d, cx, cy + 2, 30, max(2, open_ / 2 - 3), (60, 20, 20))

def smoke(d, t, x, y, n, col):
    for k in range(n):
        ph = (t * .35 + k / n) % 1.0
        ell(d, x + 22 * math.sin(ph * 6 + k), y - ph * 260, 10 + ph * 22, 10 + ph * 22,
            tuple(int(c + (255 - c) * ph) for c in col))

# ---------- 4. render ----------
def render(segs, dur):
    bg = background(); fg = foreground(); frames = OUT / 'frames'; frames.mkdir(exist_ok=True)
    n = int(dur * FPS)
    for f in range(n):
        t = f / FPS; im = bg.copy(); d = ImageDraw.Draw(im)
        sp = speaking(segs, t)
        bl_s = (t % 3.7) < .12; bl_d = ((t + 1.3) % 4.1) < .12
        for fn, who, x, bl in ((netsela_woman, 'selam', 250, bl_s), (man, 'dawit', 830, bl_d)):
            lay = Image.new('RGBA', (S(600), S(1100)), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            fn(ld, 300, 260, t, mouth(segs, who, t), bl, sp == who)
            lay = lay.resize((int(lay.width * .72), int(lay.height * .72)), Image.LANCZOS)
            im.paste(lay, (S(x) - lay.width // 2, S(700)), lay)
        im.paste(fg, (0, 0), fg); d = ImageDraw.Draw(im)
        smoke(d, t, 540, 1300, 5, (200, 200, 200))
        im = im.resize((W, H), Image.LANCZOS)
        im.save(frames / f'{f:05d}.jpg', quality=92)
        if f in (int(1.2 * FPS), n // 2, n - int(1.5 * FPS)): im.save(OUT / f'preview_{f:05d}.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', str(frames / '%05d.jpg'),
                    '-i', str(OUT / 'dialogue.wav'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-shortest', str(OUT / 'test.mp4')], check=True)
    print('video', round(dur, 2), 's', flush=True)

if __name__ == '__main__':
    spec = json.loads((HERE / 'lines.json').read_text())
    if len(sys.argv) > 1 and sys.argv[1] == 'silent':     # local picture check without the voice model
        clips = [np.sin(np.arange(int(SR * 1.6)) * 2 * np.pi * 180 / SR).astype(np.float32) * .3 * (np.sin(np.arange(int(SR * 1.6)) / SR * 18) > 0) for _ in spec['lines']]
    else:
        clips = synth(spec['lines'])
    segs, dur = timeline(spec['lines'], clips)
    render(segs, dur)
