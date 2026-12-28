"""MindLore STORY SHORTS: ~65-second vertical stories told in the strict storytelling style (story_rules.py): a claim about YOUR life, the surprising past/research, named real evidence,
the viewer's doubt answered, a loop ending. Writes scripts to story-shorts/mindlore/<id>.json; gh_story_short.py renders them with the 2D stick-man engine.
  python story_short.py <count>"""
import json, os, re, sys, random, hashlib, datetime
from pathlib import Path
B = Path(__file__).resolve().parent
BRAND = os.environ.get('BRAND', 'mindlore'); SM = BRAND == 'shelfmade'
OUT = B / 'story-shorts' / BRAND; HIST = B / ('data/mindlore/story-shorts.json' if BRAND == 'mindlore' else 'data/story-shorts-%s.json' % BRAND)
THEMES = ['working hours and rest', 'sleep', 'attention and distraction', 'memory', 'stress and fear', 'friendship and group size', 'music and emotion', 'food and mood', 'loneliness', 'boredom', 'habits',
          'crowds and strangers', 'a deadline and the knot in your stomach', 'why your heart pounds before you speak', 'why your hands sweat when you are nervous', 'why a song gives you chills', 'why you cannot fall asleep when you are tired', 'why bad news makes your chest tight', 'why you blush when someone looks at you', 'why waiting makes your skin crawl', 'why you yawn when others yawn', 'why you get hungry when you are stressed', 'time in nature', 'laughter and play', 'anger', 'curiosity', 'gratitude', 'multitasking', 'social media comparison', 'decision fatigue', 'creativity', 'dreams', 'community and belonging',
          'storytelling', 'morning light and body clock', 'silence and noise', 'learning a language', 'walking and thinking', 'money and happiness', 'touch and hugs', 'smiling and mood', 'procrastination',
          'first impressions', 'jealousy', 'trust', 'kindness', 'nostalgia', 'risk and thrill', 'sharing food', 'handwriting vs typing']

MORE_THEMES = ['why you replay embarrassing moments at night', 'why a smell can throw you back ten years', 'why you forget why you walked into a room', 'why you check your phone with no notification', 'why cold water wakes you up', 'why you talk to yourself', 'why you laugh at funerals', 'why a stranger smile feels good', 'why you get goosebumps from music', 'why the last bite tastes best', 'why you cannot tickle yourself', 'why time flies when you are busy', 'why you feel watched when alone', 'why your name catches your ear in a noisy room', 'why you crave sugar when tired', 'why you wake up just before the alarm', 'why you hold your breath when concentrating', 'why bad memories feel louder than good ones', 'why a messy desk changes your thinking', 'why you say yes when you want to say no', 'why queues feel longer than they are', 'why red makes you hungry', 'why you feel déjà vu', 'why you get a second wind', 'why your mind wanders in the shower', 'why you hate the sound of your own voice', 'why lists feel good to finish', 'why you see faces in clouds', 'why sad songs feel good', 'why you eat more with friends', 'why a deadline makes you suddenly productive', 'why you remember where you were on a big day', 'why you feel braver in a group', 'why you crave a nap at 3 pm', 'why you rewatch the same show', 'why a free sample makes you buy', 'why you cannot ignore a ringing phone', 'why gifts feel better to give', 'why you get stuck on a song', 'why you blame the weather for your mood', 'why you doubt yourself after a compliment', 'why you feel lighter after a good cry', 'why you walk faster when you are worried', 'why you open the fridge and stare', 'why you avoid the thing you love to do', 'why a pet calms you down', 'why you fidget when you are bored', 'why you remember insults for years', 'why a clean room clears your head', 'why you copy the people near you', 'why you feel sleepy after a big meal', 'why your first idea is rarely your best', 'why you feel guilty over small things', 'why you hum without noticing', 'why you pick the middle option', 'why you trust a confident voice', 'why you feel dizzy when you stand up fast', 'why you can read a mood from a face in a blink', 'why you get hiccups', 'why rain makes you sleepy', 'why you picture the worst before good news']
THEMES += MORE_THEMES
_WIN = {'on': False}
_STOP = set('why your you the and that this with from when what have does about into they them their there then than make makes feel feels'.split())
def _main_words(t): return set(w for w in re.findall(r'[a-z]{4,}', str(t).lower()) if w not in _STOP)
def _blocked(theme, h):
    # owner 2026-11-23: block any topic whose main words match the last 10 videos
    mw = _main_words(theme)
    if not mw: return False
    for i in h['items'][-10:]:
        if mw & (_main_words(i.get('theme', '')) | _main_words(i.get('title', ''))): return True
    return False
def load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d
def hist(): return load(HIST, {'items': []})
def proven_theme(h):
    """A theme next to one of MindLore's own best Shorts: same kind of question, a different feeling or habit."""
    try:
        top = load(B / 'data/analytics/summary.json', {}).get('top', {}).get(BRAND) or []
        hits = [x for x in top if int(x.get('views', 0)) >= 120 and re.match(r'(Why|How|Your?)\b', str(x.get('title', '')))]   # our own Shorts, not the old book readings
        hits = [x for x in hits if not _blocked(str(x.get('title', '')), h)]
        if not hits: return ''
        x = random.choice(hits[:4]); title = re.sub(r'[^\w\s\'-]', '', str(x['title'])).strip()
        _LEARN['on'] = title
        print('proven theme next to:', title, x.get('views'), flush=True)
        return ('a NEW everyday feeling or habit in the same style as our proven Short "%s" (%s views): '
                'the same kind of question, but a different feeling, body part or habit; never repeat or reword that title' % (title, x.get('views')))
    except Exception:
        return ''
_LEARN = {'on': ''}
_BRK = {'src': '', 'views': 0}
def pick_theme(h):
    used = [i.get('theme') for i in h['items'][-30:]]
    try:   # 2026-12-16 BREAKOUT follow-up (breakout.py) goes first: same angle as a Short that just beat 2x our median
        bf = B / ('data/breakout-ideas-%s.json' % BRAND); bq = load(bf, [])
        if bq:
            it = bq.pop(0); bf.write_text(json.dumps(bq, indent=1, ensure_ascii=False))
            _BRK.update(src=it.get('source_title', ''), views=it.get('source_views', 0)); print('breakout follow-up theme:', it['theme'], flush=True); return it['theme']
    except Exception: pass
    try:   # G4: a cloned winner idea goes first (MindLore)
        wf = B / ('data/winner-ideas-%s.json' % BRAND); q = load(wf, [])
        # owner 2026-11-23: a copied winner idea is used at most once in every 20 videos, and never if it matches the last 10 videos
        if q and not SM and not any(i.get('winner') for i in h['items'][-20:]):
            for k, t0 in enumerate(q):
                if not _blocked(t0, h):
                    q.pop(k); wf.write_text(json.dumps(q, indent=1)); _WIN['on'] = True; print('winner idea theme:', t0, flush=True); return t0
    except Exception: pass
    if SM:   # ShelfMade: "a classic book vs today"
        if len(h['items']) >= 1 and h['items'][-1].get('theme') and h['items'][-1].get('part', 1) < 3 and h['items'][-1].get('date', '') >= (datetime.date.today() - datetime.timedelta(days=3)).isoformat():
            return h['items'][-1]['theme']   # SERIES (owner OK 2026-11-11): the same book for 3 Shorts in a row, "Part 1/2/3"
        books = load(B / 'books.json', []); cand = [b for b in books if ('%s by %s' % (b['title'], b['author'])) not in used] or books
        b = random.choice(cand); return '%s by %s' % (b['title'], b['author'])
    if _ml_series_on() and h['items'] and h['items'][-1].get('series') and h['items'][-1].get('part', 1) < 3 \
            and h['items'][-1].get('date', '') >= (datetime.date.today() - datetime.timedelta(days=3)).isoformat():
        return h['items'][-1]['theme']   # 2026-12-20 B2: a MindLore series stays on one idea for 3 Shorts in a row
    used = [i.get('theme') for i in h['items'][-60:]]
    cand = [t for t in THEMES if t not in used and not _blocked(t, h)] or [t for t in THEMES if t not in used] or THEMES
    # owner 2026-12-13: half of MindLore's Shorts build on what already got views, half stay brand new ideas.
    # Before, only 1 in 4 used the learned ranking, and that ranking only looked at unused themes, so it rarely helped.
    # The proven half writes a NEW feeling next to one of our own top Shorts (data/analytics/summary.json).
    if random.random() < .5:
        t = proven_theme(h)
        if t: return t
    w = load(B / ('data/story-learn-%s.json' % BRAND), {}).get('theme') or {}   # learned from real views (story_learn.py)
    if w and random.random() > .75:
        best = sorted(cand, key=lambda t: -float(w.get(t, 0)))
        if w.get(best[0]): return best[0]
    return _radar_pick(cand)
def _radar_pick(cand):
    """DEMAND RADAR (2026-12-20, systems/mindlore/stations/ideas/demand_radar.py): a weighted random pick, themes in a topic
    family our own viewers watched more come up more often; never deterministic, every family keeps a floor weight."""
    try:
        sys.path.insert(0, str(B / 'systems/mindlore/stations/ideas')); import demand_radar as _dr
        sc, med, n = _dr.scores(load(B / 'data/analytics/mindlore.json', {}).get('videos', []))
        w = _dr.weights(sc, med) or _dr.load_weights(B)
        if w:
            ws = [_dr.weight_of(t, w) for t in cand]; pick = random.choices(cand, weights=ws, k=1)[0]
            print('demand radar pick:', pick, '| family:', _dr.family(pick), '| weight %.2f' % _dr.weight_of(pick, w), flush=True)
            return pick
    except Exception as e:
        print('demand radar skipped:', str(e)[:100], flush=True)
    return random.choice(cand)
# TOPIC MIX (owner 2026-12-19: "topic mix ... more creativity"). Measured 2026-12-19 on the last 30 titles in
# data/mindlore/story-shorts.json: 29 start with "Why", 16 with "Why You" or "Why Your". Every video was "a feeling of
# yours". Now the lanes rotate: 2 of every 6 stay "you" (our best Shorts are that kind), the other 4 are a famous
# experiment, other people, a money or choice trap, and a moment in the history of the mind. Each lane theme names a
# real study with its year, so the fact check has something to find. The lane is saved with the script and in the
# history, so the Learn station can compare lanes on real views. Off switch: publish/guard.json {"mindlore_topic_mix": false}.
LANE_ORDER = ['experiment', 'you_body', 'other_people', 'you_body', 'money_choice', 'history']
LANES = {
 'experiment': ('ONE famous real experiment told as a tiny story: what they did, what happened, the number', [
    'the invisible gorilla (Simons and Chabris, 1999)', 'the line test where people agreed with a wrong answer (Solomon Asch, 1951)', 'the rubber hand illusion (Botvinick and Cohen, 1998)',
    'the Stroop colour word test (John Ridley Stroop, 1935)', 'the doorway effect on memory (Gabriel Radvansky, 2006)', 'the cocktail party effect (Colin Cherry, 1953)',
    'London taxi drivers and their bigger memory area (Eleanor Maguire, 2000)', 'the Bobo doll and copied behaviour (Albert Bandura, 1961)', 'the peak-end rule (Daniel Kahneman, 1993)',
    'unfinished tasks stay in memory (Bluma Zeigarnik, 1927)', 'the Robbers Cave camp (Muzafer Sherif, 1954)', 'cloth mother and wire mother (Harry Harlow, 1958)']),
 'other_people': ('why OTHER people do something odd (strangers, crowds, teachers, friends), not the viewer', [
    'why nobody helps in a crowd (Darley and Latane, 1968)', 'the spotlight effect: almost nobody noticed the shirt (Thomas Gilovich, 2000)', 'the pratfall effect: a small mistake makes a person more liked (Elliot Aronson, 1966)',
    'a teacher\'s belief changes a child\'s result (Rosenthal and Jacobson, 1968)', 'the liking gap: people like you more than you guess (Erica Boothby, 2018)', 'the still face experiment with babies (Edward Tronick, 1975)',
    'a small yes leads to a big yes (Freedman and Fraser, 1966)', 'asking a favour makes people like you (Jecker and Landy, 1969)', 'seeing a face often makes people like it (Robert Zajonc, 1968)',
    'how many friends a brain can hold (Robin Dunbar, 1992)']),
 'money_choice': ('an everyday money or choice trap', [
    'too many jams, fewer buyers (Iyengar and Lepper, 2000)', 'the first number you hear bends your guess (Tversky and Kahneman, 1974)', 'the mug you own feels worth more (Kahneman, Knetsch and Thaler, 1990)',
    'a third option nobody wants changes what you pick (Joel Huber, 1982)', 'things you build yourself feel worth more (Michael Norton, 2011)', 'losing hurts about twice as much as winning feels good (Kahneman and Tversky, 1979)',
    'money already spent keeps you going (Arkes and Blumer, 1985)', 'the box already ticked decides for you (Johnson and Goldstein, 2003)', 'lottery winners were not happier (Philip Brickman, 1978)']),
 'history': ('a moment in the HISTORY of the mind: what people did or found long ago, and what it says about your day', [
    'people slept in two parts before electric light (Roger Ekirch, 2001)', 'the forgetting curve (Hermann Ebbinghaus, 1885)', 'Pavlov\'s dogs (Ivan Pavlov, 1897)',
    'the iron rod and Phineas Gage (1848)', 'the first intelligence test (Alfred Binet, 1905)', 'factory lights and watched workers (Hawthorne Works, 1924)',
    'the man who could not make new memories (Scoville and Milner, 1957)', 'the study that followed men for 80 years (Harvard Study of Adult Development, 1938)']),
}
def _guard(key):
    try: return bool(load(B / 'publish/guard.json', {}).get(key, True))
    except Exception: return True
def mix_lane(h):
    """The next lane in the rotation and its theme (a seed not used in the last 60 videos), or ('you_body', '')."""
    forced = os.environ.get('ML_MIX_LANE', '')
    lane = forced if forced in LANES or forced == 'you_body' else LANE_ORDER[sum(1 for i in h['items'] if i.get('lane')) % len(LANE_ORDER)]
    if lane == 'you_body': return lane, ''
    used = set(i.get('theme') for i in h['items'][-60:])
    what, seeds = LANES[lane]; free = [x for x in seeds if (lane + ': ' + x) not in used and not _blocked(x, h)] or [x for x in seeds if (lane + ': ' + x) not in used] or seeds
    return lane, lane + ': ' + random.choice(free)
def _ending_bad(d):
    """The loop ending must answer the opening in new words. Seen 2026-12-19: '... remember you think a post-lunch slump means laziness.'"""
    nar = str(d.get('narration', '')); hook = re.sub(r'[^a-z0-9 ]', '', str(d.get('hook', '')).lower()).strip()
    tail = re.sub(r'[^a-z0-9 ]', '', nar[len(str(d.get('hook', ''))):].lower())
    if len(hook.split()) >= 4 and hook in tail: return ['the ending repeats the opening sentence word for word; end with the answer in NEW words and reuse only one or two key words of the opening']
    return []
# vidIQ 2026-12-09: the one MindLore hit (1,023 views, "Your Kids Expect Shock") opened by breaking a belief the viewer holds.
HOOK_FLIP = ('\nHOOK (STRICT): the first sentence states a common belief the viewer holds, starting with "You think" or "You believe" '
             '(for example "You think kids love happy endings."). The second sentence breaks it with what research actually found. The surprise must arrive by second 3.\n')
def _micro_share():
    """2026-12-28: micro Shorts per 14 days, set by the channel itself (systems/mindlore/rules.yml micro_per_14_days,
    systems/mindlore/stations/learn/micro.py). 3, the old hard-coded number, when the rule cannot be read."""
    try:
        for l in (B / 'systems/mindlore/rules.yml').read_text().splitlines():
            m = re.match(r'^micro_per_14_days:\s*(\d+)', l)
            if m: return max(0, min(7, int(m.group(1))))
    except OSError: pass
    return 3


def _ml_series_on():
    """2026-12-20 B2 SERIES for MindLore: three Shorts on one idea, one a day, 'Name: ... (Part k/3)', spoken end line
    'Part N is next on MindLore.' Switch: systems/mindlore/rules.yml series (off until a test series is self-reviewed 10/10),
    or env ML_SERIES=1 for a test."""
    if SM: return False
    if os.environ.get('ML_SERIES') in ('0', '1'): return os.environ['ML_SERIES'] == '1'
    try: return any(re.match(r'\s*series:\s*on\b', l) for l in (B / 'systems/mindlore/rules.yml').read_text().splitlines())
    except OSError: return False


_VT = {'left': 1}   # 2026-12-21 VIEWER TEST arm: at most one test Short per run (the first story), see viewer_test.py


def one_viewer_test(h):
    """VIEWER TEST opener (A/B arm, 2026-12-21): a hand-written, source-checked script whose first sentence is a 2-second
    test on the viewer. It passes the SAME checks as a written story (story rules, loop ending, line quality, strict source
    check). Returns the story id, or None (then the run writes a normal story instead)."""
    import story_rules
    sys.path.insert(0, str(B / 'systems/mindlore/stations/script')); import viewer_test
    key = viewer_test.pick(h['items'])
    if not key: print('viewer test: no effect to use (switch off, bank used up or not verified)', flush=True); return None
    bad = viewer_test.rule_problems(key)
    d = viewer_test.story(key)
    if not bad:
        v, rep = story_rules.verify_claims(d, strict=True); bad = v; print('story_short: fact check:', '; '.join(rep), flush=True)
    if bad: print('viewer test: %s refused: %s' % (key, bad[:3]), flush=True); return None
    sid = 'st-%s-%s' % (datetime.date.today().strftime('%y%m%d'), hashlib.md5(d['hook'].encode()).hexdigest()[:5])
    theme = 'viewer test: ' + key
    out = {'book_id': sid, 'title': '', 'author': '', 'brand': BRAND, 'story_short': True, 'public_title': d['public_title'], 'hook': d['hook'],
           'thumbnail_headline': d['thumb'], 'sections': d['sections'], 'claims': d['claims'], 'send_line': '', 'source_url': '', 'theme': theme,
           'exp': '', 'lane': 'viewer_test', 'opening': 'viewer_test', 'opening_lab': {}, 'source_check': '', 'vtest': key}
    OUT.mkdir(parents=True, exist_ok=True); (OUT / (sid + '.json')).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    h['items'].append({'id': sid, 'title': out['public_title'], 'theme': theme, 'part': 1, 'exp': '', 'lane': 'viewer_test', 'opening': 'viewer_test',
                       'vtest': key, 'date': datetime.date.today().isoformat()}); h['items'] = h['items'][-200:]
    HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps(h, indent=1))
    print('story_short: wrote', sid, '-', out['public_title'], '| VIEWER TEST', key, flush=True)
    return sid


def one(llm_call):
    import story_rules
    h = hist(); lane = ''
    if not SM and BRAND == 'mindlore' and _VT['left'] > 0:
        _VT['left'] -= 1
        try:
            _sid = one_viewer_test(h)
            if _sid: return _sid
        except Exception as e: print('viewer test skipped:', str(e)[:160], flush=True)
    if not SM and _guard('mindlore_topic_mix'):
        _brk_waiting = bool(load(B / ('data/breakout-ideas-%s.json' % BRAND), []))
        lane, _lt = ('breakout', '') if _brk_waiting else mix_lane(h)
        if _lt: theme = _lt; print('topic mix lane:', lane, '|', theme, flush=True)
    if not (lane and lane not in ('you_body', 'breakout')): theme = pick_theme(h)
    if _BRK['src']: lane = 'breakout'
    part = (h['items'][-1].get('part', 1) + 1) if (SM and h['items'] and h['items'][-1].get('theme') == theme) else 1
    ml_series = _ml_series_on() and lane in ('', 'you_body', 'experiment', 'other_people')
    if ml_series: part = (h['items'][-1].get('part', 1) + 1) if (h['items'] and h['items'][-1].get('series') and h['items'][-1].get('theme') == theme) else 1
    recent = [i['title'] for i in h['items'][-15:]]
    _recent_words = set(w for t in recent[-10:] for w in re.findall(r'[a-z]{4,}', t.lower()))   # DIVERSITY (owner 2026-11-15: topics and openings repeated)
    # H1b TEST: our data says <=30s Shorts win ~7x; make the first 3 of every 14 days short (~30s), measured later by the scoreboard
    # vidIQ 2026-12-09 (docs/vidiq/mindlore-2026-12-09.md): viewers left after about 23 s of 50-70 s Shorts. MindLore is now about 30 s by default (70-90 words).
    # S12 TEST (docs/vidiq/VIRAL-STUDY-LOOP.md): small psychology channels got 300k-1.5M views with 8-12 s single-claim Shorts. Some of every 14 days are 30-45 word micro Shorts (3 until 2026-12-28; since then the number is rules.yml micro_per_14_days, set by the channel itself from average percentage viewed: systems/mindlore/stations/learn/micro.py).
    _lo, _hi, exp, _words = 60, 100, '', '70-90'
    if not SM and not _BRK['src'] and lane in ('', 'you_body') and not ml_series:
        try:
            _cut = (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
            if sum(1 for i in h['items'] if i.get('exp') == 's12' and i.get('date', '') >= _cut) < _micro_share(): exp = 's12'; _lo, _hi, _words = 25, 50, '30-45'
        except Exception: pass
    radar = ''
    try:
        r = load(B / 'data/radar/mindlore.json', {}); radar = '\nToday\'s winning pattern on YouTube (borrow the pattern, never the words): %s' % ((r.get('hook_patterns') or [''])[0])
    except Exception: pass
    try:
        import growth; radar += growth.guidance(BRAND)   # H1: our own measured winners/losers, a nudge not a law
    except Exception: pass
    chan = ('ShelfMade, a channel that explains classic books for modern readers: the Short is "a classic book vs today", what this old book said and what later research found. THEME BOOK' if SM else 'MindLore, a psychology channel about how your mind works, explained with real research and how people lived long ago. THEME')
    base = ('You write a 60-70 second vertical Short for %s: %s.%s\n'
            'Titles already used, do not repeat: %s.\nDIVERSITY (STRICT): the subject must be clearly DIFFERENT from every one of the last 10 titles above (different body part, animal, event or habit; no repeated key words such as face, shock, surprise, play, joy, kids if they appear above). Also vary the opening angle: study, history fact or everyday habit.\n' % (chan, theme, radar, recent) + (story_rules.MICRO if exp == 's12' else story_rules.rules('shelfmade' if SM else 'mindlore', short=True).replace('ONE narration of 150-190 words (about 60-70 seconds)', 'ONE narration of 70-90 words (about 30 seconds, ONE idea only, hook in the first 5 words)')) + HOOK_FLIP +
            'Return JSON: {"public_title": "the exact words a curious person would type into YouTube search, starting with Why or How, 4-9 words, plain words, ending with ONE fitting emoji (for example Why Songs Get Stuck In Your Head 🎶, Why You Forget Why You Walked In 🚪); never a yes/no question, no hashtags", "send_line": "one short line that makes the viewer send this to a friend, e.g. Send this to the friend who always does this.", "hook": "the exact first sentence of the narration", "thumb": "2-5 WORD CAPS HEADLINE", '
            '"narration": "'+_words+' words, first sentence EXACTLY the hook", "claims": [{"claim":"...","who":"...","year":"...","place":"..."}]}.')
    # owner 2026-12-13 (all systems): the first 1-2 seconds must make sense with the sound off. The hook is printed big at
    # the top of the Short from frame 1, so it must name an everyday moment a viewer can picture at once.
    base += ('\nSILENT HOOK (STRICT): the hook (first sentence) is shown as big text from the first frame. It must name an everyday moment a viewer '
             'can picture instantly with the sound off (a blush, a song stuck in your head, a smell from childhood), in at most 12 words. '
             'Then explain it the way you would to a curious 10-year-old: plain words, one clear cause at a time, end on the payoff, never a sign-off.\n')
    if _BRK['src']:
        base += ('\nFOLLOW-UP (STRICT): this continues our breakout Short "%s" (%s views). Copy its format exactly: a myth-busting first sentence ("You think ..."), '
                 'a "Why ..." public_title with one emoji, about 30 to 40 seconds (70-95 words), named real studies with year and place. A fresh subject: THEME above.\n' % (_BRK['src'], _BRK['views']))
    if SM: base += '\nSERIES: this is Part %d of 3 about the same book. %s Put "Part %d" at the end of public_title. Use a different famous line or idea than the earlier parts (titles so far: %s).\n' % (part, 'Start with the most famous idea of the book.' if part == 1 else 'End with a hook that makes the viewer want Part %d.' % min(part + 1, 3) if part < 3 else 'Close the series with the takeaway.', part, recent[-3:])
    base += '\nONE OPTIONAL STYLE (use it ONLY if none of the last 5 titles used a body feeling; our best MindLore Short, 2026-11-09, "Why a deadline makes your stomach knot"): start from an everyday BODY FEELING the viewer has had (knot in the stomach, racing heart, sweaty hands, chills), speak straight to them ("You feel..."), give a surprising reason from real research with TWO real numbers, and keep it about 30 seconds. When the theme allows, a title like "Why a deadline makes your stomach knot" (Why + everyday thing + makes your + body feeling) is welcome; it is a statement about the viewer, not a yes/no question.\n'
    if lane in LANES:
        base += ('\nTOPIC LANE (STRICT): this Short is %s. The THEME above names the real study and its year: tell THAT study, with its real numbers. '
                 'The first sentence still speaks to the viewer ("You think you would notice a gorilla."). The public_title still starts with Why or How, '
                 'but it must NOT contain the words You or Your: it names the thing (for example "Why Half Missed the Gorilla \U0001f98d", "How Three Lines Fooled a Room \U0001f4cf").\n' % LANES[lane][0])
    if ml_series:
        base += ('\nSERIES (STRICT): this is Part %d of 3 on this one idea. public_title is "<Series name, 2 or 3 words>: <the claim> (Part %d/3)"%s. '
                 'Each part tells a DIFFERENT real study or angle on the same idea. %s\n') % (
            part, part, (' and the series name must be exactly "%s"' % h['items'][-1].get('series_name')) if part > 1 and h['items'][-1].get('series_name') else '',
            ('The sentence before the end gives the answer in NEW words and reuses one or two key words of the first sentence. Then the very last sentence is exactly "Part %d is next on MindLore." (not counted in the word limit)' % (part + 1)) if part < 3 else 'Close the series: the last sentence ties all three parts together.')
        # 2026-12-20 8 PM CT: test Part 1s scored about 6/10 (two pivot lines back to back, stock loop endings, generic series
        # names). One worked 10/10 example teaches the shape better than more rules. The study in it is real (Freedman and Fraser,
        # 1966, Journal of Personality and Social Psychology: 76% vs 17% agreed to the big lawn sign). Never copy its words.
        base += ('\nSERIES SHAPE (STRICT): the series name is SPECIFIC to this idea (like "The Tiny Yes Trap", never "Mind Secrets" or '
                 '"Psychology Facts"). At most ONE turn line ("But...", "Here is the twist") in the whole script, never two in a row. '
                 'Do NOT end with a stock line ("And that changes everything.", "Think about that.", "Now you know.", "Wild, right?").\n'
                 'WORKED EXAMPLE of a 10/10 Part 1 (a different idea; copy its SHAPE, never its words):\n'
                 'public_title: "The Tiny Yes Trap: One Small Sticker Wins (Part 1/3)"\n'
                 'narration: "You think saying yes to something tiny costs you nothing. In 1966, Jonathan Freedman and Scott Fraser '
                 'asked California homeowners to put up a huge, ugly sign on their lawn that said Drive Carefully. Only 17 percent said yes. '
                 'Other homeowners had first been asked, two weeks earlier, to stick a tiny card in their window. Almost all agreed. '
                 'When those same people were asked about the huge sign, 76 percent said yes. The tiny yes changed how they saw '
                 'themselves: as people who help with safety. Your small yes quietly decides your next big one. Part 2 is next on MindLore."\n')
    if not SM and not ml_series: base += '\nENDING (STRICT): the last sentence gives the answer in NEW words and reuses one or two key words of the first sentence. Never repeat the first sentence itself.\n'
    prompt = base; bad = ['no usable answer']; d = None; _strict_only = None; _seen_faults = []; n = 0
    for attempt in range(4):
        try: d = llm_call(prompt)
        except Exception as e: print('story_short: writer failed:', str(e)[:120], flush=True); continue
        if not isinstance(d, dict): continue
        nar = re.sub(r'\s+', ' ', str(d.get('narration', ''))).strip(); d['narration'] = nar; d['hook'] = str(d.get('hook', '')).strip()
        d['sections'] = [{'title': 'Story', 'narration': nar}]
        n = len(nar.split()) - (6 if ml_series and part < 3 else 0); bad = []   # the fixed series line is not counted
        if not (_lo <= n <= _hi): bad.append('narration must be %s words (now %d)' % (_words, n))
        if d['hook'] and not nar.startswith(d['hook']): bad.append('the narration must start with exactly the hook sentence')
        if re.search(r'[_#*]', nar): bad.append('no underscores, hashtags or stage directions')
        _tw = set(re.findall(r'[a-z]{4,}', re.sub(r'\(part \d/3\)', '', str(d.get('public_title', '')).lower()))) - {'your', 'why', 'how', 'what', 'that', 'this', 'with', 'from', 'when', 'part', 'trap'}   # 2026-12-20: series titles all carry "(Part k/3)"; test -0247 lost 5 attempts to 'part'
        _hit = sorted(_tw & _recent_words)
        if not SM and not _BRK['src'] and len(_hit) >= 2: bad.append('the title repeats key words from recent videos (%s); choose a clearly different subject' % ', '.join(_hit[:4]))
        if not bad:
            if ml_series and part < 3:   # 2026-12-20: the fixed "Part N is next" line is the series hook; the loop echo is checked on the sentence before it (test -0112 failed 6 of 8 attempts on the echo)
                d_ = json.loads(json.dumps(d)); d_['narration'] = re.sub(r'\s*Part \d is next on MindLore\.\s*$', '', nar); d_['sections'] = [{'title': 'Story', 'narration': d_['narration']}]
                bad = story_rules.check(d_, 'mindlore', short=True)
            else: bad = story_rules.check_micro(d) if exp == 's12' else story_rules.check(d, 'shelfmade' if SM else 'mindlore', short=True)
        if not bad and not SM and exp != 's12' and not ml_series: bad = _ending_bad(d)
        if not bad and ml_series:
            if not re.search(r'\(Part %d/3\)' % part, str(d.get('public_title', ''))) or ':' not in str(d.get('public_title', '')): bad = ['public_title must be "<Series name>: <claim> (Part %d/3)"' % part]
            elif part < 3 and not nar.rstrip().endswith('Part %d is next on MindLore.' % (part + 1)): bad = ['the last sentence must be exactly "Part %d is next on MindLore."' % (part + 1)]
            else:   # 2026-12-20 8 PM CT: the three faults that kept test Part 1s at 6/10, now hard checks
                _sn = str(d.get('public_title', '')).split(':', 1)[0].strip().lower()
                _sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', re.sub(r'\s*Part \d is next on MindLore\.\s*$', '', nar)) if s.strip()]
                _turn = [bool(re.match(r"(but|yet|here'?s the (twist|catch)|here is the (twist|catch)|plot twist|now,? here)", s, re.I)) for s in _sents]
                if re.search(r'\b(mind|brain|psychology|secrets?|facts?|hacks?|tricks?)\b', _sn) and len(_sn.split()) <= 2:
                    bad = ['the series name "%s" is generic: name the idea itself (like "The Tiny Yes Trap")' % _sn]
                elif sum(_turn) > 1 or any(a and b for a, b in zip(_turn, _turn[1:])):
                    bad = ['use at most ONE turn line (But / Here is the twist) and never two in a row']
                elif _sents and len(_sents) > 1 and (lambda a, b: bool({tuple(a[k:k + 6]) for k in range(len(a) - 5)} & {tuple(b[k:k + 6]) for k in range(len(b) - 5)}))(
                        re.findall(r"[a-z']+", _sents[0].lower()), re.findall(r"[a-z']+", _sents[-1].lower())):
                    bad = ['the last sentence repeats the first one word for word: give the answer in NEW words (reuse one or two key words only)']   # test -0218 Decoy ended "remember you think your final choice is entirely your own"
                elif any(re.fullmatch(r"(that'?s it|the result\?|and that'?s it)\W*", s, re.I) for s in _sents[1:]) and sum(bool(re.fullmatch(r"(that'?s it|the result\?)\W*", s, re.I)) for s in _sents) > 1:
                    bad = ['use at most one empty beat line ("The result?") and never "That\'s it."']   # test -0218 Pygmalion
                elif _sents and re.search(r"(changes everything|think about that|now you know|wild,? right|mind[- ]?blown|isn'?t that (crazy|wild))", _sents[-1], re.I):
                    bad = ['the sentence before "Part N is next" is a stock line: end with the answer in new words']
        if not bad and BRAND == 'mindlore':   # 2026-12-20 LINE QUALITY: grammar slips and stock filler in any sentence go back to the writer
            try:
                sys.path.insert(0, str(B / 'systems/mindlore/stations/script')); import line_quality
                bad = line_quality.problems(nar, d['hook'])
                if bad: print('story_short: LINE QUALITY', bad[:3], flush=True)
            except Exception as e: print('line quality skipped:', str(e)[:120], flush=True)
        if not bad and lane in LANES and re.search(r'\byou(r)?\b', str(d.get('public_title', '')), re.I): bad = ['the public_title of this lane must not contain You or Your; name the experiment, the people or the thing']
        if not bad:
            if ml_series and part < 3:   # 2026-12-20: the "2" in "Part 2 is next" is not a claim (test -0118 lost 3 of 4 attempts to it)
                d_ = json.loads(json.dumps(d)); d_['narration'] = re.sub(r'\s*Part \d is next on MindLore\.\s*$', '', nar); d_['sections'] = [{'title': 'Story', 'narration': d_['narration']}]
                v, rep = story_rules.verify_claims(d_, strict=True)
            else: v, rep = story_rules.verify_claims(d, strict=(BRAND == 'mindlore'))
            bad = v; print('story_short: fact check:', '; '.join(rep), flush=True)
            if v and BRAND == 'mindlore': _strict_only = json.loads(json.dumps(d))   # passed every other rule; only the source check failed
            if BRAND == 'mindlore' and story_rules.LAST_OK:   # 2026-12-20: keep every claim matched to a real paper (verified study bank)
                try: story_rules.bank_add([c for c, _ in story_rules.LAST_OK], str(B), {(str(c.get('who', '')).lower(), str(c.get('year'))): w for c, w in story_rules.LAST_OK})
                except Exception as e: print('story_short: bank not saved:', str(e)[:80], flush=True)
        if not bad: break
        print('story_short: attempt %d rejected: %s' % (attempt + 1, bad[:3]), flush=True)
        # 2026-12-21 4:10 AM CT: EDIT, DO NOT RESTART. MindLore series test 50767749600 failed 4 of 4 by swinging between faults:
        # attempt 1 no claims, 2 no loop echo, 3 101 words, 4 no claims again. Each retry only heard the LAST fault and wrote a
        # fresh draft. Now every fault seen so far stays on the list, and the writer gets its own last draft to edit, with the
        # word count measured here. No rule is loosened: the same checks run on the result.
        for b in bad:
            if b not in _seen_faults: _seen_faults.append(b)
        _draft = {k: d.get(k) for k in ('public_title', 'hook', 'narration', 'claims') if k in d}
        prompt = (base + '\nYour last draft (%d words in the narration, the target is %s):\n%s\n' % (n, _words, json.dumps(_draft, ensure_ascii=False))
                  + 'EDIT that draft: keep everything that already works and fix ONLY these problems: ' + '; '.join(bad[:6])
                  + ('\nIt must ALSO still pass every earlier check, which earlier drafts failed: ' + '; '.join(x for x in _seen_faults if x not in bad)[:900] if len(_seen_faults) > len(bad) else '')
                  + '\nCount the narration words before you answer.')
        if BRAND == 'mindlore' and any('real source' in b or 'number' in b for b in bad):
            prompt += story_rules.bank_prompt(str(B))   # 2026-12-20: offer studies already matched to real papers
    else:
        if _strict_only is not None:
            # 2026-12-20 SOURCE VALVE: the strict source check refused every draft, but one draft passed every other rule.
            # It is built (MindLore keeps posting) and marked UNVERIFIED: review_publish then never auto-approves it, so it
            # only goes out if the owner reads it and approves it in the review app.
            d = _strict_only; d['source_check'] = 'unverified'; print('story_short: SOURCES UNVERIFIED, built for manual review only', flush=True)
        else:
            if _BRK['src']:   # keep the follow-up idea for the next try
                bf = B / ('data/breakout-ideas-%s.json' % BRAND); bq = load(bf, [])
                bq.insert(0, {'theme': theme, 'source_title': _BRK['src'], 'source_views': _BRK['views']}); bf.write_text(json.dumps(bq, indent=1, ensure_ascii=False))
                _BRK.update(src='', views=0)
            return None
    lab = {}
    if BRAND == 'mindlore' and exp != 's12' and _guard('mindlore_opening_lab'):   # OPENING LAB (studio idea A1, 2026-12-20)
        try:
            sys.path.insert(0, str(B / 'systems/mindlore/stations/script')); import opening_lab
            lab = opening_lab.run(d, llm_call, lambda x: story_rules.check(x, 'mindlore', short=True) + _ending_bad(x))
            print('OPENING LAB', json.dumps(lab, ensure_ascii=False), flush=True)
        except Exception as e: print('opening lab skipped:', str(e)[:160], flush=True)
    sid = 'st-%s-%s' % (datetime.date.today().strftime('%y%m%d'), hashlib.md5(d['hook'].encode()).hexdigest()[:5])
    bk = theme.split(' by ') if SM else ['', '']
    out = {'book_id': sid, 'title': bk[0], 'author': bk[-1] if SM else '', 'brand': BRAND, 'story_short': True, 'public_title': str(d.get('public_title') or d['hook'])[:95], 'hook': d['hook'], 'thumbnail_headline': str(d.get('thumb', ''))[:40].upper(),
           'sections': d['sections'], 'claims': d.get('claims', []), 'send_line': str(d.get('send_line', '')).strip()[:120], 'source_url': '', 'theme': theme, 'exp': exp, 'lane': lane, 'opening': lab.get('type', ''), 'opening_lab': lab, 'source_check': d.get('source_check', 'verified' if BRAND == 'mindlore' else '')}
    OUT.mkdir(parents=True, exist_ok=True); (OUT / (sid + '.json')).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    h['items'].append({'id': sid, 'title': out['public_title'], 'theme': theme, 'part': part, 'exp': exp, 'winner': bool(_WIN['on']), 'proven': _LEARN['on'], 'breakout': _BRK['src'], 'lane': lane, 'opening': lab.get('type', ''), 'opening_changed': bool(lab.get('changed')), 'date': datetime.date.today().isoformat(),
                       'series': bool(ml_series), 'series_name': str(d.get('public_title', '')).split(':', 1)[0].strip() if ml_series else ''}); h['items'] = h['items'][-200:]
    HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps(h, indent=1))
    print('story_short: wrote', sid, '-', out['public_title'], flush=True)
    _BRK.update(src='', views=0)
    return sid
def main(n):
    sys.path.insert(0, str(B))
    import ml_autoscripts as M
    made = 0
    # 2026-12-20 TIME BUDGET: run 50675291801 wrote one MindLore story, then spent the rest of its 90 minutes retrying a Gemini
    # writer that had hit its daily quota (429) and was cancelled at the job timeout, so the finished story was never built.
    # Stop starting new stories after STORY_BUDGET_MIN minutes (default 40) so what is written still gets built and published.
    import time as _t; _t0 = _t.time(); _budget = float(os.environ.get('STORY_BUDGET_MIN', '40')) * 60
    for _ in range(n * 2):
        if made >= n: break
        if _t.time() - _t0 > _budget: print('story_short: time budget used (%d min), keeping %d written' % (_budget // 60, made), flush=True); break
        if one(M._call): made += 1
    print('story_short: made', made); return made
if __name__ == '__main__':
    sys.exit(0 if main(int(sys.argv[1]) if len(sys.argv) > 1 else 2) else 1)
