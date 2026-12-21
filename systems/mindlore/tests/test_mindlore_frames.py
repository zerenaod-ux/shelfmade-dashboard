"""2026-12-20: no near-empty frame at a page flip or a dive (test mltest-creative-20261221-0047 had one at about 15 s)."""
import sys, unittest
from pathlib import Path
try:
    import numpy as np, cv2, cairocffi  # noqa: F401  (render.py draws with them)
except ImportError as e:   # 2026-12-21: sys-mindlore-status has no drawing libraries; this import turned it red 4 runs in a row (e.g. 50784299592)
    raise unittest.SkipTest('drawing libraries not installed here: %s' % e)
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mindlore_creative import render as r


def _share(frame, bg):
    return float(np.mean(np.max(np.abs(frame.astype(np.int16) - bg.astype(np.int16)), axis=2) > 28))


def test_transitions_never_leave_an_empty_frame():
    H, W = 1920, 1080
    r.W, r.H = W, H
    bg = np.full((H, W, 3), 20, np.uint8)
    a = bg.copy(); a[400:1500, 200:900] = 230
    b = bg.copy(); b[300:1700, 100:1000] = 200
    for kind in ('flip', 'dive', 'whip'):
        for k in np.linspace(0, 1, 11):
            out = r.transition(a, b, kind, float(k), bg)
            assert _share(out, bg) > 0.04, (kind, k)


def test_frame_line_is_set():
    assert 0 < r.FRAME_MIN_SHARE < 0.5
