"""OPENING LAB for Animation Doodles (studio idea A1, built 2026-12-20).

The opening of a Doodles Short is one tease line (the "hook") spoken over the LAST picture as a flash-forward. Until now
the story writer wrote ONE such line and it was used unseen. The lab writes several, scores every one, and uses the best.

Score of an opening, 0 to 10:
  local (always, no service needed): length, a named character, a concrete thing from the story, an open question,
        no giveaway of the punchline, not a stock phrase.
  judge (when a free model answers): "would a stranger scrolling Shorts stop for this line?" 0 to 10.
  total = judge * 0.6 + local * 0.4, or local alone when no judge answered.
The writer's own line is always a candidate, so the lab can only keep or improve it. Any failure returns the writer's line:
the lab never stops a build (owner: keep posting).

What is NOT known yet (2026-12-20): whether a higher lab score means more viewers stay. Metric to compare later:
YouTube "stayed to watch" percent per Short against the lab total saved in story.json -> opening_lab."""
import hashlib, random, re

STOCK = ('wait for the ending', 'wait for it', 'you won\'t believe', 'watch till the end', 'watch until the end', 'what happens next')
STOP = set('the a an and or but of to in on at for with his her their he she they it was is were had has that this then than so very just not no as by from into out up down did does do said leo mia'.split())


def words(t):
    return re.findall(r"[a-z']+", str(t).lower())


def local_score(hook, story):
    """0 to 10 from plain rules. story: {'shots': [{'say':..}], 'title':..}."""
    h = str(hook or '').strip(); w = words(h)
    if not w: return 0.0
    says = [str(x.get('say', '')) for x in story.get('shots', [])]
    body = set(words(' '.join(says))) - STOP
    last = set(words(says[-1] if says else '')) - STOP
    s = 0.0
    s += 2.5 if 3 <= len(w) <= 8 else 1.0 if len(w) <= 10 else 0.0          # short enough to say in about 2 s
    s += 1.5 if ('leo' in w or 'mia' in w) else 0.0                          # a person to care about
    s += 2.0 if (set(w) - STOP) & body else 0.0                              # a concrete thing from this story
    s += 2.0 if h.endswith('?') or w[0] in ('why', 'how', 'who', 'what') else 0.5   # an open question
    gave = len((set(w) - STOP) & last)
    s += 1.0 if gave <= 1 else 0.0                                           # does not repeat the punchline's words
    s += 1.0 if not any(p in h.lower() for p in STOCK) else -2.0             # not a stock phrase
    return round(max(0.0, min(10.0, s)), 2)


def ask_candidates(story, n, ask):
    says = [str(x.get('say', '')) for x in story.get('shots', [])]
    last = story.get('shots', [{}])[-1]
    j = ask('You write the first 2 seconds of funny animated YouTube Shorts.',
            'Story (narrator lines): ' + ' / '.join(says) + '\nThe Short OPENS on its LAST picture as a flash-forward: "' +
            str(last.get('act') or last.get('say') or '') + '"\nWrite %d DIFFERENT opening tease lines spoken over that picture. Each: at most 8 '
            'words, names Leo or Mia, makes a stranger need to know how it happened, true to the picture, never gives the punchline away, '
            'no "wait for it" phrases. Use different angles: a question, a shocking fact, a contrast, a number, a dare.\n'
            'JSON: {"openings": ["", ""]}' % n)
    out = []
    for o in (j or {}).get('openings', []):
        o = re.sub(r'\s+', ' ', str(o)).strip().strip('"')
        if o and len(o.split()) <= 10 and o.lower() not in [x.lower() for x in out]: out.append(o)
    return out[:n]


def ask_judge(cands, story, ask, seed='0'):
    """BLIND (2026-12-20): the lines are shown in a shuffled order and never say which one the writer wrote. On How It
    Ticks the same line scored 8 when the lab wrote it and 3 when it was shown as the current line, and the writer's line
    was always number 1 here, so a judge could learn the slot. Scores are mapped back to the original order."""
    order = list(range(len(cands))); random.Random(str(seed)).shuffle(order)
    shown = [cands[k] for k in order]
    sc = _judge_shown(shown, story, ask)
    back = [0.0] * len(cands)
    for pos, k in enumerate(order): back[k] = sc[pos]
    return back


def _judge_shown(cands, story, ask):
    says = [str(x.get('say', '')) for x in story.get('shots', [])]
    j = ask('You are a strict Shorts retention editor. You only care whether a stranger keeps watching after 2 seconds.',
            'Story: ' + ' / '.join(says) + '\nOpening lines, each spoken over the story\'s LAST picture:\n' +
            '\n'.join('%d. %s' % (k + 1, c) for k, c in enumerate(cands)) +
            '\nScore EVERY line 0 to 10: 10 = impossible to scroll past, 5 = fine, 0 = boring, confusing or spoils the ending. '
            'Use the whole range, do not give the same score twice.\nJSON: {"scores": [<one number per line, same order>]}')
    sc = (j or {}).get('scores', [])
    if len(sc) != len(cands): raise ValueError('judge gave %d scores for %d lines' % (len(sc), len(cands)))
    return [max(0.0, min(10.0, float(x))) for x in sc]


def run(story, ask=None, n=5):
    """Returns (best_line, record). story is the writer's raw story (title, hook, shots). ask(system, prompt) -> dict or raises."""
    own = str(story.get('hook') or '').strip()
    cands = [own] if own else []; notes = []
    if ask:
        try:
            for c in ask_candidates(story, n, ask):
                if c.lower() not in [x.lower() for x in cands]: cands.append(c)
        except Exception as e: notes.append('no new openings: ' + str(e)[:80])
    if not cands: return own, {'picked': own, 'by': 'none', 'candidates': [], 'notes': notes + ['nothing to choose from']}
    loc = [local_score(c, story) for c in cands]; jud = None
    if ask and len(cands) > 1:
        try: jud = ask_judge(cands, story, ask, seed=story.get('id') or story.get('title') or '0')
        except Exception as e: notes.append('no judge: ' + str(e)[:80])
    tot = [round(jud[k] * 0.6 + loc[k] * 0.4, 2) if jud else loc[k] for k in range(len(cands))]
    best = max(range(len(cands)), key=lambda k: (tot[k], -k))    # a tie keeps the earlier line (the writer's own is first)
    rec = {'picked': cands[best], 'picked_total': tot[best], 'writer_line': own, 'writer_total': tot[0] if own else None,
           'by': 'judge+local' if jud else 'local only', 'notes': notes,
           'candidates': [{'line': cands[k], 'local': loc[k], 'judge': jud[k] if jud else None, 'total': tot[k],
                           'from': 'writer' if own and k == 0 else 'lab'} for k in range(len(cands))]}
    # FAIR TEST (2026-12-20): a judge's score is not evidence (see ask_judge). Half the videos, chosen by a hash of the
    # story, keep the WRITER's line even when the lab picked another; the other half use the lab's pick. Real YouTube
    # "average percentage viewed" per video then decides (systems/doodles/stations/learn/opening_ab.py). When the pick IS
    # the writer's line there is nothing to compare and the arm is 'same'.
    arm = 'same' if best == 0 and own else ('lab' if int(hashlib.sha1(str(story.get('id') or story.get('title') or '').encode()).hexdigest(), 16) % 2 else 'writer')
    if not own: arm = 'lab'
    rec['arm'] = arm; rec['used'] = own if arm == 'writer' else cands[best]
    return rec['used'], rec
