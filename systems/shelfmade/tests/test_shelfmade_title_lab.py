import random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'systems' / 'shelfmade' / 'stations' / 'script'), str(ROOT / 'systems' / 'shared')]
import title_lab as tl

S = {'title': 'Plato: Love Is Divine Madness 💖', 'topic': 't', 'panels': [{'sentences': [{'say': 'Plato said love is a divine madness.'}]}]}
VIDS = [{'title': 'Studies In Pessimism', 'views': 416, 'published': '2026-10-14T20:26:14Z', 'duration': 'PT26S'},
        {'title': 'Plato: The Soul Lives Forever', 'views': 0, 'published': '2026-12-01T20:26:14Z', 'duration': 'PT31S'}]


def fake(cands, scores):
    def ask(sys_, p):
        if 'Write' in p: return {'titles': cands}
        lines = [l[3:] for l in p.splitlines() if l[:1].isdigit() and '. ' in l[:4]]
        return {'scores': [scores.get(l, 1) for l in lines]}
    return ask


def test_better_title_wins_blind():
    c = ['Plato: Love Makes You Beautifully Mad 💘', 'Aristotle: Wrong author 💖', 'Plato: x 💖']
    r = tl.run(S, fake(c, {'Plato: Love Makes You Beautifully Mad 💘': 8, S['title']: 5}), recent=[], videos=VIDS, rnd=random.Random(1))
    assert r['picked'] == c[0] and r['by'] == 'lab' and r['writer_score'] == 5


def test_writer_kept_on_tie_or_failure():
    c = ['Plato: Love Makes You Beautifully Mad 💘']
    r = tl.run(S, fake(c, {c[0]: 5, S['title']: 5}), recent=[], videos=VIDS)
    assert r['picked'] == S['title']
    def boom(a, b): raise RuntimeError('no model')
    assert tl.apply(S, boom)['title'] == S['title']


def test_variety_guard_drops_close_title():
    c = ['Plato: Love Is Divine Madness Indeed 💘']
    r = tl.run(S, fake(c, {c[0]: 9}), recent=['Plato: Love Is Divine Madness 💖'], videos=VIDS)
    assert r['picked'] == S['title'] and any(x.get('dropped') for x in r['candidates'])


def test_winners_uses_views():
    top, bottom = tl.winners(VIDS, n=1)
    assert top[0][1] == 416 and bottom[0][1] == 0
