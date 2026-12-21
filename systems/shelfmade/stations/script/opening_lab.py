"""OPENING LAB for ShelfMade (studio idea A1, built 2026-12-20).

The opening of a ShelfMade Short is the FIRST spoken sentence: it names the author and states the claim of the title,
while the first picture is drawn (hook-open look, voice at 0.0 s). Until now the writer wrote ONE such sentence and it
was used unseen. The lab writes several, scores every one, and the best one is spoken.

Score of an opening, 0 to 10:
  local (always, no service needed): length, names the author, carries a key word of the title, speaks to the viewer
        or opens a question or a contradiction, no stock phrase.
  judge (when a free model answers): "would a stranger scrolling Shorts stop for this sentence?" 0 to 10.
  total = judge * 0.6 + local * 0.4, or local alone when no judge answered.
The writer's own sentence is always a candidate, so the lab can only keep or improve it. Any failure returns the
writer's sentence: the lab never stops a build (owner: keep posting).
A candidate that does not name the author is thrown away before scoring: the lab must not drift off the book.
A candidate that puts invented words or a modern example in the author's mouth is thrown away too (NO INVENTED QUOTE below).

What is NOT known yet (2026-12-20): whether a higher lab score means more viewers stay. Metric to compare later:
YouTube "stayed to watch" percent per Short against the lab total saved in script.json -> opening_lab.
Self-contained on purpose: no import from another system's folder."""
import re

STOCK = ('did you know', 'wait for it', "you won't believe", 'watch till the end', 'watch until the end', 'in this video', 'what if i told you')
STOP = set('the a an and or but of to in on at for with his her their he she they it was is were had has that this then than so very just not no as by from into out up down did does do said says your you is are be'.split())


def words(t):
    return re.findall(r"[a-z']+", str(t).lower())


def author_of(title):
    """'Plato: Love Is Divine Madness' -> 'plato'. Empty when the title has no 'Author:' head."""
    head = str(title).split(':')[0] if ':' in str(title) else ''
    w = words(head)
    return w[-1] if 0 < len(w) <= 4 else ''


def local_score(line, script):
    h = str(line or '').strip(); w = words(h)
    if not w: return 0.0
    title = str(script.get('title', '')); au = author_of(title)
    key = set(words(title.split(':', 1)[-1])) - STOP
    s = 0.0
    s += 2.5 if 5 <= len(w) <= 12 else 1.0 if len(w) <= 15 else 0.0          # sayable in about 3 seconds
    s += 2.0 if au and au in w else 0.0                                       # the book's author, heard at once
    s += 1.5 if key & set(w) else 0.0                                         # the same claim as the title
    s += 1.5 if ({'you', 'your', "you're"} & set(w)) else 0.0                 # speaks to the viewer
    s += 1.5 if h.endswith('?') or {'but', 'not', 'never', 'wrong', 'lie', 'backwards', 'until', 'unless'} & set(w) else 0.5   # tension
    s += 1.0 if not any(p in h.lower() for p in STOCK) else -2.0
    if re.search(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', h) or re.search(r'\bsays?:', h.lower()): s -= 2.0   # the title read aloud ('X says: Title ⏰'), seen in build 50631237678
    return round(max(0.0, min(10.0, s)), 2)


# NO INVENTED QUOTE (2026-12-20). Owner rule in the writer (wb_writer.BOOK_TITLE): "never invent a quote". The lab broke it
# once on its first day: build 50631237678 put an everyday picture in the author's mouth ("stop blaming the traffic light").
# Two checks. LOCAL, always: words in quotation marks, or the author "says/said/wrote/warns" something that names a thing
# from long after the book (traffic light, phone, app ...). FACT JUDGE, when a free model answers: "does this sentence
# present as the author's own words or own example something that is not in the book?". A blocked lab sentence is thrown
# away before scoring. The writer's own sentence is never thrown away (the lab must not stop a build); if it is flagged
# the record says so.
# 2026-12-20 2:05 PM CT: 'shows', 'argues', 'claims', 'believes', 'insists', 'thinks' added. Test build 50670211629 picked
# "Bennett shows ..." as a NEW pattern while 'author-says' was in the last 8 (HANDBOOK gap note): it is the same opening.
SAY = ('says', 'said', 'say', 'wrote', 'writes', 'warns', 'warned', 'tells', 'told', 'called', 'calls', 'taught', 'teaches', 'begs', 'orders', 'ordered',
       'shows', 'showed', 'argues', 'argued', 'claims', 'claimed', 'believes', 'believed', 'insists', 'insisted', 'thinks', 'thought', 'reveals', 'revealed')
MODERN = ('traffic light', 'traffic', 'phone', 'smartphone', 'iphone', 'internet', 'online', 'email', 'inbox', 'app', 'apps', 'netflix', 'scroll', 'scrolling',
          'tiktok', 'instagram', 'youtube', 'feed', 'notification', 'notifications', 'wifi', 'wi-fi', 'laptop', 'computer', 'social media', 'text message',
          'texting', 'uber', 'tv', 'television', 'screen', 'screens', 'video game', 'selfie', 'google', 'podcast', 'airplane', 'plane', 'subway',
          'credit card', 'snooze', 'alarm clock', 'gym membership', 'zoom', 'wi fi', 'car', 'cars', 'highway', 'commute')


def invented(line, script):
    """Local check. Returns the reason the sentence puts invented words in the author's mouth, or ''."""
    h = str(line or ''); low = h.lower(); w = words(h); au = author_of(script.get('title', ''))
    if re.search(r'["\u201c\u201d]', h) or re.search(r"(^|\s)'[^']{6,}'", h): return 'words in quotation marks (a quote the lab cannot check)'
    if au and au in w and any(v in w[w.index(au):w.index(au) + 4] for v in SAY):
        for m in MODERN:
            if re.search(r'\b' + re.escape(m) + r'\b', low): return "the author 'says' something about '%s', which is not from the book's time" % m
    return ''


# OPENING VARIETY (2026-12-20). The lab's picks kept starting "I dare you ..." (builds of Dec 20, e.g. gh703, gh704). Owner
# direction for the system: more variety and creativity. Rule (systems/shelfmade/rules.yml opening_no_repeat_last: 8): an
# opening PATTERN used by any of the last 8 Shorts is not picked again while another candidate is left. Pattern families
# below; anything else is its first two words. The patterns of the picked openings are saved in data/wb-history.json
# ('opening_pattern' on the build's entry) so the next build sees them. If EVERY candidate repeats, the best one is
# still used (keep posting) and the record says so.
IMPERATIVE = ('stop', 'never', "don't", 'dont', 'quit', 'forget', 'imagine', 'try', 'picture', 'look', 'remember')


def pattern(line, script=None):
    h = str(line or '').strip(); w = words(h)
    if not w: return ''
    au = author_of((script or {}).get('title', ''))
    if any(x.startswith('dare') for x in w[:5]): return 'dare'
    if h.endswith('?'): return 'question'
    if w[0] in IMPERATIVE: return 'command'
    if w[:2] in (['you', 'think'], ['you', 'believe'], ['you', 'were'], ['you', 'thought']): return 'you-think'
    if au and au in w[:3] and any(x in SAY for x in w[w.index(au) + 1:w.index(au) + 2]): return 'author-says'   # 'Cicero says', 'Arnold Bennett says'
    if w[0] in ('most', 'everyone', 'everybody', 'people'): return 'most-people'
    return ' '.join(w[:2])


# FALLBACK OPENINGS (2026-12-20 2:00 PM CT). Weak spot seen in test build 50671311594: in one of three Shorts no model
# answered ("n": 1), so the writer's own line was the only candidate and it was kept although its pattern was one of the
# last 8. Variety must not depend on a model answering. When no fresh candidate is left, these fixed rewrites from the
# title are added, one per pattern family, scored by the local score only. They name the author, restate the title's
# claim in plain words and quote nothing, so they pass the no-invented-quote check.
def claim_of(title):
    c = str(title).split(':', 1)[-1] if ':' in str(title) else str(title)
    c = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]', '', c).strip().rstrip('.!?')
    keep = {'I', 'God'}                                            # titles are Title Case; spoken and shown in plain case
    return ' '.join(x if x in keep else x.lower() for x in c.split()) if c else ''


def fallbacks(script):
    t = str(script.get('title', '')); cl = claim_of(t)
    # 2026-12-20 ~7:45 PM CT: series test 50707676149 spoke "Stop for ten seconds and hear More: labor six hours and gain freedom ⏰."
    # (emoji, the series tag and the title's capitals inside a spoken line). The claim is cleaned before it is spoken.
    cl = re.sub(r'\(Part \d+/\d+\)', '', re.sub(r'[^\w\s\'\-,.!?$%]', '', cl or '')).strip(' ,.')
    cl = cl[:1].lower() + cl[1:] if cl else cl
    # 2026-12-20: the title's own head ("Lao Tzu: ..."), not its last word: build 50680838653 spoke "Why did Tzu believe".
    head = t.split(':', 1)[0].strip() if ':' in t else ''
    au = head if author_of(t) and 0 < len(head.split()) <= 4 else author_of(t).title()
    if not au or not cl: return []
    return [
        'Why did %s believe %s?' % (au, cl),                       # question
        'Most people miss what %s saw: %s.' % (au, cl),             # most-people
        'Remember this one thing %s knew: %s.' % (au, cl),          # command
        'You were never told this about %s: %s.' % (au, cl),        # you-think
        'Here is the hard truth from %s: %s.' % (au, cl),           # 'here is'
    ]


def ask_fact(cands, script, ask):
    """Fact judge. Returns a list of True/False (True = invented), same order. Raises when the answer cannot be used."""
    j = ask('You check first sentences of Shorts about classic books. You are strict and you know the books.',
            'Title: "%s". The body of the script: %s\nCandidate first sentences:\n' % (script.get('title', ''), ' / '.join(body(script))) +
            '\n'.join('%d. %s' % (k + 1, c) for k, c in enumerate(cands)) +
            '\nFor EVERY sentence answer true or false: does it present, as the author\'s OWN words or OWN example, something that is not in the book '
            '(an invented quote, or a modern everyday example such as a traffic light or a phone put in the author\'s mouth)? '
            'A plain restatement of the book\'s idea in today\'s words, or a question to the viewer, is false.\nJSON: {"invented": [true, false, ...]}')
    fl = (j or {}).get('invented')
    if not isinstance(fl, list) or len(fl) != len(cands): raise ValueError('fact judge gave no usable answer')
    return [bool(x) if not isinstance(x, str) else x.strip().lower() == 'true' for x in fl]


def body(script, n=6):
    return [str(s.get('say', '')) for p in script.get('panels', []) for s in p.get('sentences', [])][:n]


def ask_candidates(script, n, ask, avoid=(), push=''):
    says = body(script); au = author_of(script.get('title', ''))
    av = ('Do NOT start like these recent openings (pattern names): %s. ' % ', '.join(sorted(set(avoid)))) if avoid else ''
    av = push + av
    j = ask('You write the first sentence of 45-second YouTube Shorts about classic books.',
            av + 'Title: "%s"\nThe script so far: %s\nThe FIRST sentence now is: "%s"\nWrite %d DIFFERENT first sentences to replace it. '
            'Each: at most 12 words, names %s, states the SAME idea as the title, only what is really in this book, never an invented quote, '
            'plain words a 12-year-old knows, never "Did you know". The second sentence of the script must still follow naturally. '
            'Use different angles: a contradiction, a question to the viewer, the cost of ignoring it, a dare, the surprising consequence first.\n'
            'JSON: {"openings": ["", ""]}' % (script.get('title', ''), ' / '.join(says), says[0] if says else '', n, au.title() or 'the author'))
    out = []
    for o in (j or {}).get('openings', []):
        o = re.sub(r'\s+', ' ', str(o)).strip().strip('"')
        if not o or len(o.split()) > 14 or o.lower() in [x.lower() for x in out]: continue
        if au and au not in words(o): continue                                # must stay on the book
        out.append(o)
    return out[:n]


def ask_judge(cands, script, ask):
    j = ask('You are a strict Shorts retention editor. You only care whether a stranger keeps watching after 3 seconds.',
            'A Short about a classic book, title "%s". Possible FIRST sentences, spoken while the first picture is drawn:\n' % script.get('title', '') +
            '\n'.join('%d. %s' % (k + 1, c) for k, c in enumerate(cands)) +
            '\nScore EVERY sentence 0 to 10: 10 = impossible to scroll past, 5 = fine, 0 = dull, vague or sounds like a school lesson. '
            'Use the whole range, do not give the same score twice.\nJSON: {"scores": [<one number per sentence, same order>]}')
    sc = (j or {}).get('scores', [])
    if len(sc) != len(cands): raise ValueError('judge gave %d scores for %d sentences' % (len(sc), len(cands)))
    return [max(0.0, min(10.0, float(x))) for x in sc]


# 2026-12-20 ~8:45 PM CT: the lab picked "Ignore Marden, and bad thoughts will ruin your life." (series test 50714460351,
# total 9.0): a dare aimed at the AUTHOR reads as 'do not listen to this book'. Such a line is thrown away like an invented quote.
DISMISS = ('ignore', 'forget', 'skip', 'dismiss', 'doubt', 'mock', 'reject', 'disobey', 'defy')


def misreads(line, script):
    w = words(line); au = author_of(str(script.get('title', '')))
    if au and len(w) > 1 and w[0] in DISMISS and au in w[1:3]: return 'tells the viewer to %s the author' % w[0]
    if au and ("don't listen to " + au) in str(line).lower(): return 'tells the viewer not to listen to the author'
    return ''


# SIBLING SHORTS (2026-12-21 6:10 AM CT). Daily build run of 00:37 UTC Dec 21 built short1 (Lubbock) and short2 (Aristotle) side
# by side (matrix jobs). Neither could see the other's pick (each saves its pattern only after it is built), no model answered,
# and both took the same best fallback: "Most people miss what ... saw" twice in a row. Rule now: a Short knows its place in the
# run (slot: short1 = 0, short2 = 1, second = 2, series = 3) and takes the slot-th best FRESH pattern family, not the best one.
# When only the fixed fallbacks are fresh, families are taken in the fixed FALLBACK_ORDER (not by score), so siblings can never
# pick the same family. With model candidates the ranking is per script, so a clash is still possible but needs two scripts
# to rank families the same way AND share a top family; the history check in status.py still reports any repeat.
FLOOR = 7.0      # an opening must reach this lab total, or the lab rewrites (see apply)
REWRITES = 2
FALLBACK_ORDER = ['question', 'most-people', 'command', 'you-think', 'here is']
SLOTS = {'short1': 0, 'short2': 1, 'second': 2, 'series': 3}


def run(script, ask=None, n=5, recent=(), slot=0, push=''):
    """Returns (best_sentence, record). ask(system, prompt) -> dict, or raises. recent = opening patterns of the last Shorts.
    slot = this Short's place among the Shorts built side by side in the same run (see SIBLING SHORTS)."""
    recent = [r for r in recent if r]
    says = body(script, 1); own = says[0].strip() if says else ''
    cands = [own] if own else []; notes = []
    if ask:
        try:
            for c in ask_candidates(script, n, ask, recent, push):
                if c.lower() not in [x.lower() for x in cands]: cands.append(c)
        except Exception as e: notes.append('no new openings: ' + str(e)[:80])
    if not cands: return own, {'picked': own, 'by': 'none', 'candidates': [], 'notes': notes + ['nothing to choose from']}
    blocked = []; first = 1 if own else 0                         # the writer's own sentence (index 0) is never thrown away
    why = [invented(c, script) or misreads(c, script) for c in cands]
    if ask and len(cands) > first:
        try:
            for k, bad in enumerate(ask_fact(cands, script, ask)):
                if bad and not why[k]: why[k] = 'fact judge: not in the book, presented as the author\'s own words or example'
        except Exception as e: notes.append('no fact judge: ' + str(e)[:60])
    if own and why[0]: notes.append('the writer\'s own sentence is flagged and kept: ' + why[0])
    blocked = [{'line': cands[k], 'why': why[k]} for k in range(first, len(cands)) if why[k]]
    cands = [c for k, c in enumerate(cands) if k < first or not why[k]]
    loc = [local_score(c, script) for c in cands]; jud = None
    if ask and len(cands) > 1:
        try: jud = ask_judge(cands, script, ask)
        except Exception as e: notes.append('no judge: ' + str(e)[:80])
    tot = [round(jud[k] * 0.6 + loc[k] * 0.4, 2) if jud else loc[k] for k in range(len(cands))]
    pat = [pattern(c, script) for c in cands]
    fresh = [k for k in range(len(cands)) if pat[k] not in recent]
    nfb = 0
    if recent and not fresh:                                      # FALLBACK OPENINGS: variety without any model
        for f in fallbacks(script):
            if f.lower() in [x.lower() for x in cands] or invented(f, script) or misreads(f, script) or pattern(f, script) in recent: continue
            cands.append(f); loc.append(local_score(f, script)); pat.append(pattern(f, script)); nfb += 1
            if jud: jud.append(None)
            tot.append(loc[-1])
        fresh = [k for k in range(len(cands)) if pat[k] not in recent]
        if nfb: notes.append('no fresh candidate from the models; %d fixed rewrites added (fallback)' % nfb)
    pool = fresh or list(range(len(cands)))
    if recent and not fresh: notes.append('every candidate repeats a recent opening pattern; best used anyway (keep posting)')
    best = max(pool, key=lambda k: (tot[k], -k))    # a tie keeps the earlier one (the writer's own is first)
    if slot and fresh:                               # SIBLING SHORTS: the slot-th best fresh family
        fams = {}
        for k in sorted(fresh, key=lambda k: (-tot[k], k)): fams.setdefault(pat[k], k)
        if nfb and all(k >= len(cands) - nfb for k in fresh):   # only fixed fallbacks are fresh: fixed order, never by score
            order = [f for f in FALLBACK_ORDER if f in fams] + [f for f in fams if f not in FALLBACK_ORDER]
        else:
            order = list(fams)
        best = fams[order[slot % len(order)]]
        notes.append('sibling slot %d: took fresh family %d of %d (%s)' % (slot, slot % len(order) + 1, len(order), pat[best]))
    rec = {'picked': cands[best], 'picked_total': tot[best], 'writer_line': own, 'writer_total': tot[0] if own else None,
           'by': 'judge+local' if jud else 'local only', 'notes': notes, 'blocked': blocked, 'pattern': pat[best], 'recent_patterns': list(recent), 'slot': slot,
           'candidates': [{'line': cands[k], 'local': loc[k], 'judge': jud[k] if jud else None, 'total': tot[k],
                           'from': 'writer' if own and k == 0 else 'fallback' if k >= len(cands) - nfb else 'lab', 'pattern': pat[k]} for k in range(len(cands))]}
    return cands[best], rec


def apply(script, ask=None, n=5, recent=(), slot=0):
    """Put the best opening into the script (first sentence of the first panel) and save the record on the script.
    The picture of that sentence is kept; its anchor word is moved to a word the new sentence really has."""
    best, rec = run(script, ask, n, recent, slot)
    # FLOOR (2026-12-21 8:50 AM CT): the Dec 21 daily build spoke "Nietzsche introduced the idea of eternal recurrence, that
    # everything repeats forever." (total 4.8): the best of five weak lines won because nothing forced a rewrite. Below
    # FLOOR the lab asks again, told what scored low and why, up to REWRITES more rounds, and keeps the best line seen.
    # Still below after that: the best is used and the record says so (keep posting).
    tries = 0
    while ask and (rec.get('picked_total') or 0) < FLOOR and tries < REWRITES:
        tries += 1
        push = ('The best first sentence so far scored only %.1f of 10: "%s". It reads like a definition or a school lesson. '
                'Write sharper ones: the surprising consequence first, a contradiction, or a direct claim to the viewer about THEIR life. '
                % (rec.get('picked_total') or 0, best))
        b2, r2 = run(script, ask, n, recent, slot, push)
        if (r2.get('picked_total') or 0) > (rec.get('picked_total') or 0): best, rec = b2, r2
    rec['floor'] = {'floor': FLOOR, 'rewrite_rounds': tries, 'met': (rec.get('picked_total') or 0) >= FLOOR}
    if not rec['floor']['met']: rec.setdefault('notes', []).append('below the floor %.1f after %d rewrite rounds; best used (keep posting)' % (FLOOR, tries))
    try:
        s0 = script['panels'][0]['sentences'][0]
        if best and best != s0.get('say'):
            s0['say'] = best
            it = s0.get('item')
            if isinstance(it, dict) and it.get('anchor'):
                w = re.findall(r"[A-Za-z0-9$%']+", best)
                if str(it['anchor']).lower() not in [x.lower() for x in w]:
                    it['anchor'] = next((x for x in w if len(x) > 3), w[0])
    except Exception as e:
        rec.setdefault('notes', []).append('not applied: ' + str(e)[:80])
    script['opening_lab'] = rec
    return script


def recent_patterns(hist, last=8):
    """Opening patterns of the last `last` Shorts that went through the lab (data/wb-history.json entries)."""
    return [str(e.get('opening_pattern')) for e in (hist or []) if isinstance(e, dict) and e.get('opening_pattern')][-last:]


def remember(hist, script, rec):
    """Write the picked pattern onto this build's history entry (the newest one for this topic). Returns True when written."""
    for e in reversed(hist or []):
        if isinstance(e, dict) and e.get('topic') == script.get('topic') and not e.get('opening_pattern'):
            e['opening_pattern'] = rec.get('pattern', ''); e['opening'] = rec.get('picked', '')[:160]; return True
    return False
