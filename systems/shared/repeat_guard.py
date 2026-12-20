"""REPEAT GUARD (2026-12-20, shared by every brand's booking step).

Why: on 2026-12-20 STATUS-NOW (from tools/repeat_watch.py, report only) showed videos already BOOKED that repeat an
earlier one: ShelfMade gh680 "Allen: Thought Shapes Reality" vs gh557 "Allen: Your Thoughts Shape Destiny" (4 days
apart), gh702 vs gh623 (Emerson), 4 Allen and 4 Emerson Shorts inside one week; MindLore gh629 vs gh528 (old smells,
9 days), gh683 vs gh636 (afternoon slump, 7 days). Two more (gh697, gh701) had been caught by hand the same morning.
Every brand had its own builder check, none looked at what was already booked or posted. This does, at booking time.

check() says whether a video may take a slot. It never deletes anything: the booking step simply does not book a
repeat now and records why; the slot goes to the next waiting video. A held video is checked again on every run and
books once it no longer repeats (the earlier one is older than `days`, or the author crowd has thinned).
Title words are compared (same method as tools/repeat_watch.py), so a pair is a strong hint, not proof.

Settings per brand, in systems/<brand>/rules.yml (plain `key: value` lines, no yaml library needed):
  repeat_guard: on|off          repeat_days: 30      repeat_like: 0.3
  repeat_author_days: 7         repeat_author_max: 2
"""
import datetime, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from repeat_watch import words, like, author   # noqa: E402  one definition of "same topic" for report and guard

DEFAULTS = {'repeat_guard': 'on', 'repeat_days': 30, 'repeat_like': 0.3, 'repeat_author_days': 7, 'repeat_author_max': 2}


def settings(brand):
    s = dict(DEFAULTS)
    p = ROOT / 'systems' / brand / 'rules.yml'
    if p.is_file():
        for line in p.read_text().splitlines():
            m = re.match(r'\s*(repeat_[a-z_]+|repeat_guard)\s*:\s*([^#\s]+)', line)
            if m and m.group(1) in s:
                v = m.group(2); s[m.group(1)] = v if m.group(1) == 'repeat_guard' else type(DEFAULTS[m.group(1)])(v)
    return s


def when(x):
    if isinstance(x, datetime.datetime): return x
    return datetime.datetime.fromisoformat(str(x).replace('Z', '+00:00'))


_PART = __import__('re').compile(r'\(Part \d+/\d+\)')


def same_series(t1, t2):
    """2026-12-20 SERIES (idea B2): two marked parts of one series (same author prefix, both '(Part k/n)') are meant to sit
    together: they are not a repeat of each other and do not count as an author crowd."""
    a1, a2 = str(t1 or '').split(':', 1)[0].strip().lower(), str(t2 or '').split(':', 1)[0].strip().lower()
    return bool(_PART.search(t1 or '') and _PART.search(t2 or '') and a1 and a1 == a2)


def check(brand, title, slot, history, cfg=None):
    """history: list of (when, title, id) already posted or booked on this channel (any order).
    Returns None when the video may book at `slot`, else a one-line reason."""
    cfg = cfg or settings(brand)
    if str(cfg['repeat_guard']).lower() in ('off', 'false', '0', 'no'): return None
    t = when(slot); w = words(title); a = author(title)
    near = []
    for at, t0, vid in history:
        try: at = when(at)
        except (ValueError, TypeError): continue
        gap = abs((t - at).total_seconds()) / 86400
        if same_series(title, t0): continue
        if gap <= cfg['repeat_days']:
            s = like(w, words(t0))
            if s >= cfg['repeat_like']:
                return 'same topic as %s "%s" (%s, %.1f days apart, like %.2f)' % (vid, t0, at.strftime('%Y-%m-%d'), gap, s)
        if a and author(t0) == a and gap < cfg['repeat_author_days']: near.append(at)
    if a and near:
        # the most crowded window of repeat_author_days that contains this slot
        times = sorted(near + [t]); span = datetime.timedelta(days=cfg['repeat_author_days']); worst = 0
        for x in times:
            if x <= t < x + span or x - span < t <= x:
                worst = max(worst, sum(1 for y in times if x <= y < x + span))
        if worst > cfg['repeat_author_max']:
            return '%d Shorts by %s inside %d days (limit %d)' % (worst, a, cfg['repeat_author_days'], cfg['repeat_author_max'])
    return None
