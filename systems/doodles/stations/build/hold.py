"""HOLD BEAT for Doodles (2026-12-20, studio idea A4 experiment 1 for Doodles).

Why: the leaving-point map (sys-doodles-leaving-map, run 50688266567, 2026-12-20 22:25 UTC, 5 Shorts, YouTube
audienceWatchRatio divided by its start value): median 97% still watching at 3 s, 5% at 95% of the video, and all 15
named big falls between 5.3 and 9.2 s. ShelfMade (4.7 to 11 s) and MindLore (4.5 to 9 s) lose viewers in the same stretch.

What it is: from 4.8 s to 9.6 s a small storybook paper tag rises at the lower middle of the frame: "Wait for it..." in
the Doodles font (Fredoka One) with one dot per story shot still to come, lit as each shot starts. When the last shot
(the punchline) starts it pops back for 1.3 s as "THERE IT IS!". Fixed words only, so it never says anything new about
the story; it sits above the Shorts caption area (YouTube covers about the bottom 15%).

Switch (one place): systems/doodles/rules.yml hold_beat: on | off | run_parity. run_parity = on for builds whose GitHub
run id is odd, so the same run's write and render jobs agree. DOODLES_HOLD_BEAT=1/0 forces it (test builds).
Arm is written to data/doodles/storybook-history.json by daily.py write ("hold", "run") and read by
stations/learn/experiment.py.
"""
import os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYS = HERE.parents[1]                      # systems/doodles
FONT = HERE.parents[3] / 'tools' / 'fonts' / 'FredokaOne-Regular.ttf'
T0, T1, PAY = 4.8, 9.6, 1.3                # seconds; PAY = how long the pay-off tag stays
WAIT, THERE = 'Wait for it...', 'THERE IT IS!'


def on():
    f = os.environ.get('DOODLES_HOLD_BEAT', '')
    if f == '1': return True
    if f == '0': return False
    try:
        if str(SYS) not in sys.path: sys.path.insert(0, str(SYS))
        import rules
        v = str(rules.load().get('hold_beat', 'off')).lower()
    except Exception:
        return False
    if v == 'run_parity':
        rid = os.environ.get('GITHUB_RUN_ID', '')
        return rid.isdigit() and int(rid) % 2 == 1
    return v == 'on'


def run_id():
    rid = os.environ.get('GITHUB_RUN_ID', '')
    return int(rid) if rid.isdigit() else None


def _tag(text, size):
    """A cream paper tag (RGBA numpy array) with dark-brown rounded text, drawn once."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(FONT), size)
    l, t, r, b = font.getbbox(text)
    tw, th = r - l, b - t
    pw, ph = tw + 2 * 46, th + 2 * 30 + 34          # room under the words for the dots
    img = Image.new('RGBA', (pw + 12, ph + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 10, pw + 8, ph + 10), radius=40, fill=(60, 40, 25, 90))        # soft shadow
    d.rounded_rectangle((2, 2, pw, ph), radius=40, fill=(255, 246, 224, 245), outline=(96, 62, 36, 255), width=5)
    d.text((2 + 46 - l, 2 + 26 - t), text, font=font, fill=(96, 62, 36, 255))
    a = np.array(img)                                                                         # RGBA
    return a[:, :, [2, 1, 0, 3]].copy(), (2 + 46, 2 + 26 + th + 22, tw)                       # BGRA, dot row (x0, y, width)


class Beat:
    """Draws the hold beat onto rendered BGR frames. shots: make.py timing() list (t0, t1 per shot)."""

    def __init__(self, shots, W=1080, H=1920):
        self.W, self.H = W, H
        self.starts = [s['t0'] for s in shots]
        self.pay_t = self.starts[-1] if len(self.starts) > 1 else None
        self.wait, self.wdots = _tag(WAIT, 64)
        self.there, _ = _tag(THERE, 76)
        self.cy = int(H * 0.73)                       # tag centre; Shorts captions sit below about 85%

    def info(self):
        return {'hold_beat': True, 'from_s': T0, 'to_s': T1, 'payoff_s': self.pay_t, 'words': [WAIT, THERE]}

    @staticmethod
    def _ease(x):
        x = min(1., max(0., x)); return x * x * (3 - 2 * x)

    def _blend(self, frame, tag, cx, cy, alpha, scale=1.0):
        import cv2, numpy as np
        if alpha <= 0.01: return frame
        if abs(scale - 1) > 0.01:
            tag = cv2.resize(tag, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        h, w = tag.shape[:2]
        x0, y0 = int(cx - w / 2), int(cy - h / 2)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(self.W, x0 + w), min(self.H, y0 + h)
        if xa >= xb or ya >= yb: return frame
        t = tag[ya - y0:yb - y0, xa - x0:xb - x0]
        a = (t[:, :, 3:4].astype(np.float32) / 255.0) * alpha
        roi = frame[ya:yb, xa:xb].astype(np.float32)
        frame[ya:yb, xa:xb] = (roi * (1 - a) + t[:, :, :3].astype(np.float32) * a).astype(np.uint8)
        return frame

    def draw(self, frame, t):
        import cv2
        if T0 <= t < T1 + 0.3:
            k_in = self._ease((t - T0) / 0.3); k_out = 1 - self._ease((t - T1) / 0.3)
            a = min(k_in, k_out)
            cy = self.cy + (1 - k_in) * 40                                   # rises 40 px as it appears
            frame = self._blend(frame, self.wait, self.W / 2, cy, a)
            if a > 0.05:                                                      # dots: one per shot from now to the punchline
                h, w = self.wait.shape[:2]
                todo = [s for s in self.starts if s > T0 - 0.01] or self.starts[-1:]
                n = min(len(todo), 9)
                x0, yrow, tw = self.wdots
                gap = min(46, tw / max(1, n))
                left = self.W / 2 - w / 2 + x0 + (tw - gap * (n - 1)) / 2
                ytop = cy - h / 2 + yrow
                for i, st in enumerate(todo[:n]):
                    lit = t >= st
                    last = i == n - 1
                    col = (36, 120, 235) if lit else (190, 205, 225)              # BGR: warm orange when lit
                    r = 15 if last else 11
                    if last and not lit:                                          # the punchline dot pulses
                        r = int(12 + 4 * abs(((t * 2.2) % 2) - 1))
                    c = (int(left + i * gap), int(ytop))
                    y0, y1 = max(0, c[1] - 16), min(self.H, c[1] + 16)       # blend a thin strip only (fast)
                    x0s, x1s = max(0, c[0] - 16), min(self.W, c[0] + 16)
                    strip = frame[y0:y1, x0s:x1s]; ov = strip.copy()
                    cv2.circle(ov, (c[0] - x0s, c[1] - y0), r, col, -1, cv2.LINE_AA)
                    cv2.addWeighted(ov, a, strip, 1 - a, 0, strip)
        if self.pay_t is not None and self.pay_t <= t < self.pay_t + PAY + 0.25:
            u = (t - self.pay_t)
            k_in = self._ease(u / 0.18); k_out = 1 - self._ease((u - PAY) / 0.25)
            pop = 1.0 + 0.18 * max(0, 1 - u / 0.25)                           # a small pop, then settles
            frame = self._blend(frame, self.there, self.W / 2, self.cy, min(k_in, k_out), pop)
        return frame
