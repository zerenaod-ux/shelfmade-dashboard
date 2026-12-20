"""OPENING LAB for MindLore (studio idea A1, built 2026-12-20).

For every accepted script the writer is asked for five different first sentences (a living moment, a question, a
mistake, a surprise, the payoff first). A second call judges all six (the five plus the one already written) the way
a stranger scrolling Shorts would. The best one is used, but only if the script still passes every storytelling rule
with it; otherwise the written opening stays. The type and all scores are saved in the script file and in the topic
history, so the Learn station can later compare the opening type with the real "stayed to watch" number.

Why (measured on How It Ticks, YouTube Studio, read 2026-12-19): Shorts that kept 41 to 53 percent of viewers got
about 1,000 views; those that kept 37 percent or less got 3 to 157. The first two seconds decide that number.

It never blocks a build: any failure keeps the written opening and says why.
Off switch: publish/guard.json {"mindlore_opening_lab": false}.
Used by story_short.py one(); run by hand: see systems/mindlore/tests/test_opening_lab.py for the call shape."""
import copy, re

TYPES = [('moment', 'a living everyday moment the viewer is in right now, in the present tense'),
         ('question', 'a short open question the viewer answers in their head (never a yes/no question)'),
         ('mistake', 'a belief the viewer holds that is wrong, starting with "You think" or "You believe"'),
         ('surprise', 'the most surprising real number or year of the script, said first'),
         ('payoff', 'the payoff first: the answer in one plain line, so the rest of the video explains it')]
MIN_GAIN = 1   # a new opening must beat the written one by at least this many points (of 10) to replace it


def _first_rest(d):
    nar = str(d.get('narration', '')).strip(); hook = str(d.get('hook', '')).strip()
    if hook and nar.startswith(hook): return hook, nar[len(hook):].strip()
    parts = re.split(r'(?<=[.!?])\s+', nar, 1)
    return parts[0], (parts[1] if len(parts) > 1 else '')


def write_options(d, call):
    first, rest = _first_rest(d)
    last = re.split(r'(?<=[.!?])\s+', rest)[-1] if rest else ''
    p = ('A 30 second psychology Short starts with this first sentence:\n"%s"\nThe rest of the narration (do not change it):\n"%s"\n\n'
         'Write FIVE different first sentences that could replace the first one, one of each type:\n%s\n'
         'Rules for every one: at most 12 words; plain spoken words a 10 year old knows; it must contain "you" or "your" or a number; '
         'use ONLY facts that are in the narration above, never a new fact, name or number; it must lead naturally into the second sentence; '
         'it must share at least one key word with the closing line "%s"; no hashtags, no emoji, no quotes.\n'
         'Return JSON: {"openings": [{"type": "moment", "text": "..."}, {"type": "question", "text": "..."}, {"type": "mistake", "text": "..."}, '
         '{"type": "surprise", "text": "..."}, {"type": "payoff", "text": "..."}]}'
         % (first, rest, '\n'.join('- %s: %s' % t for t in TYPES), last))
    r = call(p); out = []
    for o in (r or {}).get('openings', []) if isinstance(r, dict) else []:
        t = re.sub(r'\s+', ' ', str(o.get('text', ''))).strip().strip('"')
        ty = str(o.get('type', '')).strip().lower()
        if t and ty in dict(TYPES) and len(t.split()) <= 14 and not re.search(r'[#_*]', t): out.append({'type': ty, 'text': t})
    return out


def judge(opts, d, call):
    p = ('You are a stranger scrolling YouTube Shorts on a phone. You do not know this channel. A psychology Short titled "%s" can open with '
         'one of these first sentences, spoken and shown big on screen in the first two seconds:\n%s\n'
         'For each one: would you stop scrolling and keep watching? Be strict and honest: most Shorts are swiped away. A vague or slow line gets 3 '
         'or less. A line that makes you need the next sentence gets 8 or more.\n'
         'Return JSON: {"scores": [{"n": 1, "score": 1 to 10, "why": "a few words"}, ...]} with one entry for every line.'
         % (d.get('public_title', ''), '\n'.join('%d. %s' % (i + 1, o['text']) for i, o in enumerate(opts))))
    r = call(p)
    for s in (r or {}).get('scores', []) if isinstance(r, dict) else []:
        try:
            i = int(s.get('n')) - 1
            if 0 <= i < len(opts): opts[i]['score'] = max(1, min(10, int(s.get('score')))); opts[i]['why'] = str(s.get('why', ''))[:90]
        except (TypeError, ValueError): pass
    return opts


def kind_of(text):
    low = str(text).lower().strip()
    if re.match(r'you (think|believe|assume|were told)', low): return 'mistake'
    if low.endswith('?'): return 'question'
    if re.search(r'\d', ' '.join(low.split()[:4])): return 'surprise'
    return 'moment'


def run(d, call, check):
    """d: the accepted script (hook, narration, sections...). Changes d in place when a better opening wins.
    Returns the record that is saved with the script: options, scores, picked, type, changed, note."""
    first, rest = _first_rest(d)
    rec = {'written': first, 'type': kind_of(first), 'changed': False, 'options': [], 'note': ''}
    try:
        opts = [{'type': 'written', 'text': first}] + write_options(d, call)
        if len(opts) < 3: rec['note'] = 'the writer gave too few openings; the written one stays'; return rec
        opts = judge(opts, d, call); rec['options'] = opts
        if 'score' not in opts[0] or sum(1 for o in opts if 'score' in o) < 3:
            rec['note'] = 'the judge gave no usable scores; the written one stays'; return rec
        base = opts[0]['score']
        for o in sorted([o for o in opts[1:] if 'score' in o], key=lambda o: -o['score']):
            if o['score'] < base + MIN_GAIN: break
            d2 = copy.deepcopy(d); d2['hook'] = o['text']; d2['narration'] = (o['text'] + ' ' + rest).strip()
            d2['sections'] = [{'title': 'Story', 'narration': d2['narration']}]
            bad = check(d2)
            if bad: o['rejected'] = str(bad[0])[:120]; continue
            d.update(hook=d2['hook'], narration=d2['narration'], sections=d2['sections'])
            rec.update(changed=True, type=o['type'], picked=o['text'], score=o['score'], written_score=base); return rec
        rec.update(picked=first, score=base, written_score=base, note='the written opening scored best or the better ones broke a rule')
    except Exception as e:
        rec['note'] = 'skipped: ' + str(e)[:120]
    return rec
