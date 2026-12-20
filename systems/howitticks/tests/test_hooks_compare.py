import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import hooks_compare as h


def _r(rw, pct, ripe=True): return {'rewritten': rw, 'pct': pct, 'ripe': ripe}


def test_waits_until_ripe():
    v = h.verdict([_r(True, 50), _r(True, 50, False), _r(False, 40), _r(False, 40), _r(False, 40)])
    assert v['verdict'].startswith('not yet')


def test_verdicts():
    assert h.verdict([_r(True, 50)] * 3 + [_r(False, 40)] * 3)['verdict'] == 'rewritten hooks hold better'
    assert h.verdict([_r(True, 41)] * 3 + [_r(False, 40)] * 3)['verdict'].startswith('no clear')
