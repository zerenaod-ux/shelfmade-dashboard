"""SERIES WITH A HOOK for Doodles (studio idea B2, 2026-12-20 11:00 PM CT): three Leo and Mia Shorts in ONE place with ONE running
problem that gets worse each part, each ending with a spoken line that points to the next part.

Why: a single Doodles Short ends and the viewer has nothing to come back for. A run of three gives a reason to follow.
Built the same way as ShelfMade's (systems/shelfmade/stations/ideas/series.py): parts are never promised for "tomorrow",
because booking fills the nearest free slot; the line says "Part N is next", which is true whatever the slot.

Switch: systems/doodles/rules.yml  series: off | on   (or DD_SERIES=1 in a test build). OFF by default; it goes on only after
a test of the writer scores 10/10 (doodles/HANDBOOK.md, B2 section, has every test with its date and score).
Pace: at most one part per build day, and a new series at most once every SERIES_GAP_DAYS days.
State lives on the build's entry in data/doodles/storybook-history.json: 'series': {'id': <place>, 'part': 1..3, 'of': 3,
'problem': <the running problem>}.
When ON, the series decides the PLACE and passes the running problem to the writer; the Ideas station's pick is then skipped
for that build only (a series part is one build a day at most, so the Ideas pick still runs on every other build)."""
import datetime, os
from pathlib import Path

PARTS = 3
SERIES_GAP_DAYS = 7
MARK = ' (Part %d/%d)'
HERE = Path(__file__).resolve().parent


def on():
    if os.environ.get('DD_SERIES') == '1': return True
    try:
        import sys; sys.path.insert(0, str(HERE.parents[1])); import rules
        return str(rules.load().get('series', 'off')).lower() == 'on'
    except Exception:
        return False


def _day(e):
    try: return datetime.date(int(e['id'][:4]), int(e['id'][4:6]), int(e['id'][6:8]))
    except Exception: return None


def active(days):
    """The open series (fewer than PARTS parts built) as its last entry's 'series' dict, or None."""
    last = next((e for e in reversed(days) if isinstance(e, dict) and e.get('series')), None)
    if not last or last['series'].get('part', PARTS) >= PARTS: return None
    return last['series']


def next_part(days, today, new_place=None, new_problem=None):
    """The series part this build should make, or None. Continues an open series (one part a day), otherwise starts a new one
    in new_place with new_problem when the gap allows."""
    a = active(days)
    if a:
        built = [e for e in days if (e.get('series') or {}).get('id') == a['id']]
        if built and _day(built[-1]) == today: return None
        return {'id': a['id'], 'part': a['part'] + 1, 'of': PARTS, 'problem': a['problem'], 'prev': a.get('prev', '')}
    last = next((e for e in reversed(days) if e.get('series')), None)
    if last and _day(last) and (today - _day(last)).days < SERIES_GAP_DAYS: return None
    if not new_place: return None
    return {'id': new_place, 'part': 1, 'of': PARTS, 'problem': new_problem}   # problem None: the writer names it (JSON field "problem")


def writer_note(sp):
    """Extra instruction for the story writer."""
    step = {1: 'Part 1: the problem starts small and Leo thinks he has it handled.',
            2: 'Part 2: the same problem comes back BIGGER; Leo tries a new fix that makes it worse.',
            3: 'Part 3, the finale: the problem peaks and gets a surprising, satisfying payoff that closes the series. The peak must '
               'come from the running problem itself, never from an outside accident such as a sneeze, wind or someone bumping '
               'into things (test 50777159282, 9/10: part 3 waited for a sneeze).'}[sp['part']]
    # 2026-12-21 5:05 AM CT: test 50775695082 scored 5/10. Part 1 named its problem "The Magnetic Frost" (it was a coin frozen
    # to a cold ledge); part 2 took the NAME literally, added magnetism, a heat ray and "blue fuzz", and the editor called the
    # jump jarring with no internal logic. So the problem is now a plain sentence of what physically goes wrong, later parts
    # see what happened before, and they may only escalate that same cause. No writer rule is changed.
    prob = ('Running problem (the SAME cause in every part): %s.' % sp['problem']) if sp.get('problem') else \
        ('Invent ONE small everyday running problem for this place. Put it in a JSON field "problem" as a plain sentence that says '
         'exactly what physically keeps going wrong (like "things stick to the ice-cold metal ledge"), never a made-up name.')
    prev = (' What happened in the earlier part: %s. Continue from it: the same cause comes back bigger, with no new powers, '
            'gadgets, magic or science that the earlier part did not show.' % sp['prev']) if sp.get('prev') else ''
    # 2026-12-21 6:00 AM CT: test 50780127768 scored 8/10: part 3 jumped from "the table tipped over" to Leo floating on a
    # few balloons, and one line spoke as "the narrator". Each step must follow from the one before and stay physically possible.
    logic = (' Every escalation must follow step by step from what happened just before, and stay physically possible for a real '
             'person in a real room (nobody floats, flies or turns into an object). Lines are only what we see and what Leo or Mia say; '
             'never mention a narrator.')
    return (' SERIES (part %d of %d), same place every part. %s %s%s%s Every part must work alone for a new viewer.'
            % (sp['part'], sp['of'], prob, step, prev, logic))


def mark(title, sp):
    """The title with its (Part N/3) mark, added once, after the writer's title fit."""
    m = MARK % (sp['part'], sp['of'])
    return str(title).replace(m, '').strip() + m


def finish(shots, sp):
    """The spoken pointer to the next part, added AFTER the punchline on the punchline's picture (not on the last part), so
    the twist keeps its timing. Returns the shots list."""
    if sp['part'] < sp['of'] and shots:
        shots.append({'still': shots[-1]['still'], 'say': 'Part %d is next on Leo and Mia.' % (sp['part'] + 1), 'cam': 'faces', 'hold': 0.6})
    return shots
