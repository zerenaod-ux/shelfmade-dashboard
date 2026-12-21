"""Floors for the ShelfMade Opening Lab and Title Lab (2026-12-21 8:50 AM CT, no network).

Why: the Dec 21 daily build (run 50817151780) spoke a 4.8 opener ("Nietzsche introduced the idea of eternal recurrence,
that everything repeats forever.") and posted a 4.0 title ("Hawkins: Follow this blueprint for certain results"),
because the best of weak candidates always won. Below the floor (7.0) each lab now asks again, up to 2 more rounds."""
import random, sys
from pathlib import Path
S = Path(__file__).resolve().parents[1]
ROOT = S.parents[1]
sys.path[:0] = [str(S), str(S / 'stations' / 'script'), str(ROOT / 'systems' / 'shared')]
import opening_lab as OL, title_lab as TL


def script():
    return {'title': 'Nietzsche: Break Free From Endless Cycles', 'panels': [{'sentences': [
        {'say': 'Nietzsche introduced the idea of eternal recurrence, that everything repeats forever.', 'item': {'kind': 'icon', 'anchor': 'recurrence'}},
        {'say': 'Picture a giant hourglass on your table.'}]}]}


STRONG = 'Nietzsche says you would relive this exact day forever.'


def test_opening_below_floor_gets_rewritten():
    calls = {'n': 0}
    def ask(s, p):
        if 'openings' in p:
            calls['n'] += 1
            if 'scored only' in p: return {'openings': [STRONG]}
            return {'openings': ['Nietzsche wrote about repeating.']}
        if 'scores' in p:
            lines = [l for l in p.splitlines() if l[:1].isdigit()]
            return {'scores': [10 if STRONG in l else 2 for l in lines]}
        return {}
    s = OL.apply(script(), ask)
    rec = s['opening_lab']
    assert s['panels'][0]['sentences'][0]['say'] == STRONG
    assert rec['floor']['rewrite_rounds'] >= 1 and rec['floor']['met']
    assert calls['n'] >= 2


def test_opening_floor_never_stops_a_build():
    def ask(s, p):
        if 'openings' in p: return {'openings': ['Nietzsche wrote about repeating.']}
        if 'scores' in p:
            lines = [l for l in p.splitlines() if l[:1].isdigit()]
            return {'scores': [1] * len(lines)}
        return {}
    s = OL.apply(script(), ask)
    assert s['opening_lab']['floor']['rewrite_rounds'] == OL.REWRITES and not s['opening_lab']['floor']['met']
    assert s['panels'][0]['sentences'][0]['say']                      # something is always spoken (keep posting)


def test_title_below_floor_gets_rewritten():
    T = {'title': 'Hawkins: Success Is a Manufactured Product 🏭', 'topic': 't', 'panels': [{'sentences': [{'say': 'Hawkins proves success is a machine you build yourself.'}]}]}
    good = 'Hawkins: Your Habits Are Already Building You 🔨'
    def ask(s, p):
        if 'Write' in p:
            return {'titles': [good] if 'scored only' in p else ['Hawkins: Follow this blueprint for certain results 📜']}
        lines = [l[3:] for l in p.splitlines() if l[:1].isdigit() and '. ' in l[:4]]
        return {'scores': [9 if l == good else 3 for l in lines]}
    r = TL.run(T, ask, recent=[], videos=[], rnd=random.Random(1))
    assert r['picked'] == good and r['floor']['met'] and r['floor']['rewrite_rounds'] == 1
