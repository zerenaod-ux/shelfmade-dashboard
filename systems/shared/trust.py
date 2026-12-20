"""TRUST LEVELS (E1, owner idea 2026-12-19; built 2026-12-20 3:3x PM CT): per channel, how much the owner wants to see.

  level 1: the owner approves every video (nothing is approved by itself)
  level 2: Shorts whose checks all pass are approved by themselves after the hold; long videos wait for the owner
  level 3: every video whose checks all pass is approved by itself after the hold (Shorts and long); the owner sees only failures
Always, at every level: a style test (a new look) and a video with a flagged check wait for the owner.

The levels live in publish/trust.json; the owner changes them with the workflow trust-level.yml (linked from the app).
Starting levels keep TODAY's behaviour (measured from autopilot.py and ce-autopilot on 2026-12-20): ShelfMade, MindLore and
Doodles: autopilot approves checks-ok Shorts AND long videos -> level 3. How It Ticks: content-engine ce-autopilot off since
2026-11-17 -> level 1. Geary Town and Eri-Doodles: autopilot never decides kids cards -> level 1.
Only ShelfMade, MindLore and Doodles can be changed here today: their cards are decided by shelfmade-dashboard autopilot.py.
How It Ticks, Geary Town and Eri-Doodles show their level and stay at 1 until their own autopilots read this file."""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / 'publish' / 'trust.json'
START = {'shelfmade': 3, 'mindlore': 3, 'doodles': 3, 'howitticks': 1, 'geary': 1, 'eri': 1}
CHANGEABLE = ('shelfmade', 'mindlore', 'doodles')
LONG_KINDS = ('mlfull', 'shfull', 'ddfull')


def levels(path=FILE):
    try: d = json.loads(Path(path).read_text()).get('levels', {})
    except Exception: d = {}
    out = dict(START); out.update({k: int(v) for k, v in d.items() if str(v) in ('1', '2', '3')}); return out


def auto_ok(brand, kind='', path=FILE):
    """May autopilot approve a checks-ok, non-style-test card of this brand and kind? (style tests and flags are handled by the caller)"""
    lv = levels(path).get(brand or 'shelfmade', 1)
    if lv >= 3: return True
    if lv == 2: return (kind or '') not in LONG_KINDS
    return False


def set_level(brand, level, when, path=FILE):
    if brand not in CHANGEABLE: raise ValueError('%s cannot be changed here yet (its autopilot does not read this file)' % brand)
    if int(level) not in (1, 2, 3): raise ValueError('level must be 1, 2 or 3')
    try: d = json.loads(Path(path).read_text())
    except Exception: d = {}
    d.setdefault('levels', dict(START))[brand] = int(level)
    d.setdefault('log', []).insert(0, {'at': when, 'brand': brand, 'level': int(level)})
    d['log'] = d['log'][:40]
    Path(path).write_text(json.dumps(d, indent=1) + '\n'); return d
