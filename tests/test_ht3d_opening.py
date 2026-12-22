"""2026-12-22: How It Ticks opening rule. Builds a tiny film whose first second is empty."""
import json, subprocess, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
cv2 = pytest.importorskip('cv2')
import numpy as np
import ht3d_opening as O


def _film(p, empty):
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '360x640', '-r', '10', '-i', '-', '-f', 'lavfi', '-i', 'sine=d=8',
                           '-shortest', '-pix_fmt', 'yuv420p', str(p)], stdin=subprocess.PIPE)
    for i in range(80):
        f = np.full((640, 360, 3), 90, np.uint8)
        if not (empty and i < 10):
            for k in range(6): cv2.rectangle(f, (60 + 40 * k, 300), (80 + 40 * k, 500), (255, 255, 255), -1)
        ff.stdin.write(f.tobytes())
    ff.stdin.close(); ff.wait(); return p


def test_an_empty_start_is_found_and_fixed_and_a_good_one_is_left_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(O, 'PLANS', tmp_path / 'none.json')
    good, bad = _film(tmp_path / 'good.mp4', False), _film(tmp_path / 'bad.mp4', True)
    assert O.check(good)[0] and not O.check(bad)[0]
    assert O.ready(good) == good
    out = O.ready(bad); assert out != bad and O.check(out)[0] and abs(O.seconds(out) - O.seconds(bad)) < 0.2


def test_a_problem_never_stops_a_post(tmp_path):
    p = tmp_path / 'x.mp4'; p.write_bytes(b'not a film'); assert O.ready(p) == p


def test_every_plan_is_usable():
    for tag, p in json.loads(O.PLANS.read_text()).items(): assert tag.startswith('ce-') and p['from'] > 0 and len(p.get('badge', 'a b').split()) in (2, 3, 4)


def test_only_booked_films_with_the_old_opening_are_replaced(monkeypatch):
    import yt_ht as Y
    got = []; monkeypatch.setattr(Y, 'replace', lambda a, s, pairs: got.extend(t for t, _ in pairs)); monkeypatch.setattr(Y, 'park_pending', lambda a, s: got.append('parked'))
    tags = list(json.loads(O.PLANS.read_text()))[:4]; far = '2099-01-01T00:00:00Z'
    st = {'done': {tags[0]: {'due': far}, tags[1]: {'due': far, 'opening': 'fixed'}, tags[2]: {'due': '2020-01-01T00:00:00Z'}}, 'to_park': {'x': {}}}
    Y.fix_openings('', st, {t: {'video': 'u'} for t in tags}); assert got == [tags[0], 'parked']


def test_a_newer_render_is_used_instead_of_the_old_file():
    import yt_ht as Y
    assert 'ht3d-garage_door-51140244960' in Y.newer_file('ce-20261216-1055-garagedoor', 'old') and Y.newer_file('ce-none', 'old') == 'old'
