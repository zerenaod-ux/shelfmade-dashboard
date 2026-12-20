"""D3 sound identity (2026-12-20): pieces are made, the switch turns it off, and a failure never blocks a film."""
import json, os, sys, wave, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import ht3d_identity as hi


def _wav(p, secs=6.0, sr=24000):
    t = np.arange(int(secs * sr)) / sr; x = 0.2 * np.sin(2 * np.pi * 200 * t)
    with wave.open(p, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype(np.int16).tobytes())


def test_pieces():
    assert 0.8 < len(hi.signature()) / hi.SR < 1.0
    assert len(hi.signature(gap=0.06)) < len(hi.signature())
    assert abs(len(hi.whoosh()) / hi.SR - 0.35) < 0.01
    b = hi.bed(10, 'bright'); assert len(b) == 10 * hi.SR and abs(b).max() <= 1.0001


def test_off_and_failure():
    d = tempfile.mkdtemp(); tr = os.path.join(d, 't.wav'); _wav(tr)
    tl = os.path.join(d, 'tl.json'); Path(tl).write_text(json.dumps({'beats': [{'start': 0.2}, {'start': 3.0}]}))
    os.environ['HT3D_IDENTITY'] = 'off'
    try: assert hi.add(tr, tl, os.path.join(d, 'o.wav')) == tr
    finally: os.environ.pop('HT3D_IDENTITY')
    assert hi.add(tr, os.path.join(d, 'missing.json'), os.path.join(d, 'o.wav')) == tr


def test_adds_layer():
    d = tempfile.mkdtemp(); tr = os.path.join(d, 't.wav'); _wav(tr)
    tl = os.path.join(d, 'tl.json'); Path(tl).write_text(json.dumps({'beats': [{'start': 0.2}, {'start': 3.0}]}))
    out = hi.add(tr, tl, os.path.join(d, 'o.wav'))
    assert out.endswith('o.wav') and os.path.getsize(out) > 1000
