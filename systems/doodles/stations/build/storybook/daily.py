"""OWN LANE COPY (2026-12-20, road plan Phase 1 step A, step 2): copied from doodles_engine/storybook; that folder
stays as the parked original until this copy is proven on a real build and ENGINE in ../build.py points here.
Daily Doodles STORYBOOK Short (owner 2026-12-15 7:50 AM CT: "change our style to this... very creative, tons of
different stories, different scenarios, different clothes and acting; make the system build that way").

Steps (doodles-storybook.yml runs them on a free GitHub runner):
  write  -> a NEW short story with a free LLM (llm.py: Groq, Cerebras, OpenRouter, keyless...). Every day a different
            place, season, outfits and kind of story (picked from the pools below, never the same as the last 30 days).
            Output: work/story.json (narration per shot) and doodles_engine/cutout/sb/<id>.json (Kaggle stills jobs).
  stills -> (the workflow) free Kaggle FLUX.2 klein: one MASTER picture of Leo and Mia in that place and outfits, then
            every acting shot as an edit of that master (same room, same clothes, only the acting changes), plus a
            prop close-up for the hook.
  render -> make.py: narrator (Kokoro af_heart), soft music, slow camera, cuts on the words. Nobody talks on screen.
  pack   -> a release doodles-sb-<id> with final.mp4, POST_THIS.txt and STYLE.txt=creative, so review_publish.py opens the
            normal Doodles review card. Naod approves in the app; the publisher posts to YouTube, Instagram and TikTok.
usage: python daily.py write OUT_DIR   |   python daily.py check OUT_DIR STILLS_DIR   |   python daily.py pack OUT_DIR VIDEO"""
import datetime, hashlib, json, os, random, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]   # own lane copy (2026-12-20): systems/doodles/stations/build/storybook -> repo root
HIST = ROOT / 'data' / 'doodles' / 'storybook-history.json'
JOBS_DIR = ROOT / 'doodles_engine' / 'cutout' / 'sb'

PLACES = ['a cozy cafe counter', 'a sunny city park bench', 'a small home kitchen', 'a living room sofa', 'a rainy bus stop',
          'a sandy beach with umbrellas', 'a quiet library table', 'a supermarket aisle', 'a busy gym', 'a bakery shop window',
          'a campsite with a tent at dusk', 'a snowy street with lights', 'a movie theater row', 'a bowling alley lane',
          'a train seat by the window', 'an airport gate with suitcases', 'a back yard garden', 'an art class with easels',
          'an ice cream truck line', 'a laundromat with round washers', 'a pet shop', 'a bookstore corner', 'a farmers market stall',
          'a rooftop at sunset', 'a classroom after school', 'a pizza restaurant booth', 'a car on a road trip', 'a picnic blanket',
          'a hotel lobby', 'a skating rink', 'a doctor waiting room', 'a music store with guitars', 'a fishing dock on a lake',
          'a hardware store', 'a birthday party room with balloons', 'a museum hall with a dinosaur skeleton']
COLD = ('puffer', 'beanie', 'raincoat', 'sweater', 'hoodie', 'flannel', 'leather jacket', 'scarf', 'turtleneck', 'cardigan', 'knit')
WARM = ('t-shirt', 'hawaiian', 'polo', 'sundress', 'overalls', 'dress', 'apron', 'denim jacket', 'sports jacket')
OUTFITS = {'leo': ['mustard-yellow hoodie and jeans', 'red flannel shirt', 'navy raincoat', 'green puffer jacket and beanie',
                   'white t-shirt and denim jacket', 'orange sweater', 'striped polo shirt', 'grey hoodie and cap',
                   'blue pajamas', 'brown leather jacket', 'chef apron over a t-shirt', 'hawaiian shirt'],
           'mia': ['teal sweater and jeans', 'yellow raincoat', 'pink cardigan', 'white puffer jacket and scarf',
                   'denim overalls', 'red hoodie', 'lavender dress', 'black turtleneck', 'green sundress', 'striped sweater',
                   'sports jacket', 'cozy cream knit sweater']}
KINDS = ['a sneaky plan that backfires', 'a competition that ends in a surprise tie', 'a misunderstanding that turns sweet',
         'a tiny disaster handled badly then well', 'a bet one of them loses in a funny way', 'a surprise gift gone wrong then right',
         'trying to look cool and failing', 'a secret one of them hides badly', 'being too proud to ask for help',
         'a small act of kindness with a funny twist', 'a rule one of them breaks with a twist ending', 'learning a new skill clumsily']

SYSTEM = ("You write very short, funny, warm STORYBOOK Shorts for the YouTube channel Animation Doodles (Leo and Mia, two young "
          "adult friends, Pixar-style 3D). A narrator tells the story in third person, past tense, like a children's book read "
          "to adults, with comic timing. Leo and Mia NEVER speak on screen; the narrator may quote a short line ('\"Look!\" said Leo.'). "
          "Every narrator line is one shot; the picture for that shot shows Leo and Mia ACTING what the line says (face, hands, "
          "props). Answer with JSON only.")

PROMPT = """Write today's story.
Place: {place}. Season/time: {season}. Leo wears {leo}. Mia wears {mia}. Kind of story: {kind}.
Must NOT repeat these recent titles or ideas: {recent}

Rules:
- 20 to 24 shots. Each "say" is ONE narrator sentence or two very short ones, at most 12 words. 125 to 155 words in total (about 45 to 58 s read briskly; owner 2026-12-18: Shorts run 40 to 60 s; owner 2026-12-16: longer with MORE STORY, never slower).
- Shot 1 is the hook and uses "pic": "master" (the opening picture): its line must grab attention at once (a want, a problem,
  a dare), and the opening picture must show it.
- Every other shot has "pic": "act" and "act": what CHANGES in the picture versus the opening picture, written for an image
  editor: both characters' faces, eyes, hands and pose, and the exact state of the props (for example "the plate is now empty").
  Keep it physically simple: one pose per character, no motion blur, no text, no speech bubbles, mouths closed or a simple
  reaction shape (laugh, gasp, grin). Never add new people.
- EVERY picture is a small edit of the ONE opening picture: same place, same camera, nobody leaves or arrives. Props can be
  held, eaten, bitten, broken, spilled, covered, put on, or dropped right there; they can NOT fly across the room, vanish into
  something, or swap places. Write only what a single still picture can show.
- CONTINUITY: a lasting change (a stain, glitter on a sweater, a broken cup, an empty plate, a hat put on) must be written again in
  EVERY later "act", so the pictures stay consistent.
- Story shape: setup (what they want), a first attempt that goes wrong, a SECOND bigger attempt or misunderstanding that goes
  even more wrong, then a twist that pays off the setup, the punchline, and one quick button line after it (a tiny extra joke).
  The funniest line is the punchline; the button is short. Concrete, visual, never vague lines like "laughter filled the room".
- End with a twist and a short punchline. The last shot should be a clear emotional picture (laugh, shock, proud grin).
- "cam" for each shot, one of: push, pull, still, left, right, pushleo, pushmia, faces (faces = tight on both faces, props out of shot).
- "master": one paragraph describing the opening picture: {place}, both characters standing or sitting side by side facing the camera,
  waist-up, the key props visible, the light and mood.
- "title": 4 to 8 words for YouTube with one emoji that TEASES the joke without giving the ending away (e.g. "He Said He Lifts. Then This"), true to the story, ends with " | Leo & Mia".
- "hook": a tease line of at most 8 words spoken over the LAST picture at the very start (a flash-forward), e.g. "Why is Leo steaming?" or "Who got the umbrella?". It must make people want to see how it happened, and it must match the last picture.
- "caption": two short lines (a teaser and a question for the comments), then 5 hashtags including #AnimationDoodles #LeoAndMia #Shorts.
ONLY Leo and Mia exist in the pictures: no other people, kids, crowds, staff or animals, and the narrator never mentions anyone else.
Model of the tone (do not copy the topic): "One cookie." / "Two very hungry people." / "Leo had a plan." / "\"Look, Mia! A puppy!\" said Leo." /
"Mia did not look. Mia never looks." / "Plan B. There was no plan B." / "Then Mia did something Leo never saw coming. She shared." /
"Just... not equally." / "Mia always wins."  Short, concrete, visual, a clear want, a plan, a fail, a twist that pays off.
JSON: {{"title":"","hook":"","idea":"one line","master":"","shots":[{{"say":"","pic":"close|master|act","act":"","cam":""}}],"caption":""}}"""


def season(d):
    m = d.month
    return {12: 'winter, December holidays', 1: 'winter', 2: 'late winter', 3: 'spring', 4: 'spring', 5: 'late spring',
            6: 'summer', 7: 'summer', 8: 'late summer', 9: 'early autumn', 10: 'autumn', 11: 'late autumn'}[m]


def pick(pool, used, rnd):
    left = [p for p in pool if p not in used] or pool
    return rnd.choice(left)


def title_words(t):
    """Same count as systems/doodles/stations/check/check.py: words before the ' | Leo & Mia' tag, emoji not counted."""
    return len(re.findall(r"[A-Za-z0-9']+", str(t or '').split('|')[0]))


def title_limits():
    try:
        sys.path.insert(0, str(ROOT / 'systems' / 'doodles')); import rules as _r
        r = _r.load(); return int(r.get('title_words_min', 4)), int(r.get('title_words_max', 8))
    except Exception: return 4, 8


def fit_title(title, story, ask=None):
    """TITLE RULE AT BUILD TIME (2026-12-20). Owner rule 4 to 8 words (systems/doodles/rules.yml). Build 8593 went to
    review with a 9-word title because bank stories skip valid() and the check station only reported. Now every title is
    fitted BEFORE render: a model shortens it (twice at most); if none answers, the first 8 words are kept with the emoji.
    The check station then STOPS any title still outside the rule (doodles-storybook.yml)."""
    lo, hi = title_limits(); t = re.sub(r'\s+', ' ', str(title or '')).strip()
    if lo <= title_words(t) <= hi: return t
    head = t.split('|')[0].strip(); tag = ' | ' + t.split('|', 1)[1].strip() if '|' in t else ''
    for _ in range(2 if ask else 0):
        try:
            j = ask('You write YouTube Shorts titles.', 'Rewrite this title in %d to %d words, same meaning, same tease, keep its emoji, '
                    'no ending spoiled: "%s"\nStory: %s\nJSON: {"title": ""}' % (lo, hi, head, ' / '.join(str(x.get('say', '')) for x in story.get('shots', []))[:1200]))
            n = re.sub(r'\s+', ' ', str((j or {}).get('title', ''))).strip().strip('"').split('|')[0].strip()
            if lo <= title_words(n) <= hi: print('TITLE FIXED', repr(head), '->', repr(n), flush=True); return n + tag
        except Exception as e: print('title fix:', str(e)[:80], flush=True)
    emo = ''.join(ch for ch in head if ord(ch) > 0x2600)
    toks = head.split(); keep, n = [], 0
    for w in toks:
        c = len(re.findall(r"[A-Za-z0-9']+", w))
        if n + c > hi: break
        keep.append(w); n += c
    n2 = ' '.join(keep).rstrip(' .,;:-') + ((' ' + emo) if emo and emo not in ' '.join(keep) else '')
    print('TITLE CUT', repr(head), '->', repr(n2), flush=True)
    return n2 + tag


def _who(story):
    """Whose story it is, from the narrator lines: 'leo', 'mia' or '' (both, or not clear)."""
    says = [str(x.get('say', '')).strip() for x in story.get('shots', [])]
    leo = sum(1 for t in says if re.match(r'(Leo|He)\b', t)); mia = sum(1 for t in says if re.match(r'(Mia|She)\b', t))
    return 'leo' if leo >= 2 * max(mia, 1) else ('mia' if mia >= 2 * max(leo, 1) else '')


def title_fits_story(title, story):
    """Title Case, and a title that says only 'she/her' is not put on Leo's story (nor 'he/his/him' on Mia's)."""
    head = str(title or '').split('|')[0]
    words = re.findall(r"[A-Za-z']+", head)
    if any(len(w) >= 4 and w[0].islower() for w in words) or (words and words[0][0].islower()): return False
    low = [w.lower() for w in words]; he = any(w in ('he', 'his', 'him') for w in low); she = any(w in ('she', 'her', 'hers') for w in low)
    who = _who(story)
    return not ((who == 'leo' and she and not he) or (who == 'mia' and he and not she))


def rule_title(title, story, ask=None):
    """HOW/WHY TITLE AT BUILD TIME (2026-12-22). The owner's title rule (title_rule.py: starts with How or Why, 4 to 8
    words, one emoji at the end) was only applied by the review job, which sees the caption, NOT the story. Build
    20261222-6f59 was written as 'Ten Minutes to Choose One Donut'; the review job turned it into 'How she takes forever
    to choose' (card 748): the wrong person (it is Leo's story) and lower case. Now the title is made to follow the rule
    HERE, with the narrator lines in front of the writer, and it must be Title Case and name the right person. A title
    that already follows the rule is kept. If no writer answers, the title stays as it is and the review job's rewrite
    remains the last net, as before."""
    try:
        if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
        import title_rule
    except Exception: return title
    if title_rule.ok(title, 'doodles') and title_fits_story(title, story): return title
    lo, hi = title_limits(); head = str(title or '').split('|')[0].strip()
    lines = ' / '.join(str(x.get('say', '')) for x in story.get('shots', []))[:1200]
    for _ in range(2 if ask else 0):
        try:
            j = ask('You write YouTube Shorts titles.', 'Rewrite this title so it follows the rule exactly.\nRULE: %s\nAlso: %d to %d words, Title Case '
                    '(Every Main Word Starts With A Capital), keep the emoji of the current title, tease the joke without giving the ending away. '
                    'Leo is a man (he, his) and Mia is a woman (she, her): the title must be about the right one.\n'
                    'Current title: "%s"\nThe story, line by line: %s\nJSON: {"title": ""}' % (title_rule.RULE, lo, hi, head, lines))
            n = re.sub(r'\s+', ' ', str((j or {}).get('title', ''))).strip().strip('"').split('|')[0].strip() + title_rule.SERIES
            if title_rule.ok(n, 'doodles') and lo <= title_words(n) <= hi and title_fits_story(n, story):
                print('TITLE RULE', repr(head), '->', repr(n), flush=True); return n
            print('title rule: answer refused:', repr(n), flush=True)
        except Exception as e: print('title rule:', str(e)[:80], flush=True)
    return title


def retry_note(s, why):
    """2026-12-21 4:20 AM CT: a rejected draft goes back to the writer WITH its faults, to be edited, not thrown away.
    Before this, all 8 tries sent the same prompt, so a writer that broke a rule once broke it again (Doodles series tests
    50732172037 and 50732389359: 0/10, part 1 never passed). The rules in valid() are unchanged."""
    try: draft = json.dumps({k: s.get(k) for k in ('title', 'problem', 'shots') if k in s}, ensure_ascii=False)[:3500]
    except Exception: draft = ''
    # 2026-12-21 5:40 AM CT: say each fault as an instruction. Test 50778753778 lost part 2 to "167 words" and "shot 14 needs
    # movement" 9 times in a row: the writer did not know the limit, nor that "needs movement" means the line names a big motion
    # (skating, falling, jumping...) that a still picture cannot show.
    plain = []
    for w in why[:8]:
        w = str(w); m = re.fullmatch(r'(\d+) words', w); k = re.match(r'shot (\d+) ', w)
        if m:
            n = int(m.group(1)); plain.append('the spoken lines add up to %d words; they must add up to 115 to 160, so %s about %d words'
                                              % (n, 'cut' if n > 160 else 'add', (n - 150) if n > 160 else (125 - n)))
        elif k and 'movement' in w:
            plain.append('shot %s says a big motion (skate, spin, crash, fall, throw, chase, dance, slip, launch, lunge, jump, fly, run, '
                         'topple, tumble) that a still picture cannot show: rewrite that line without any of those words' % k.group(1))
        elif k and 'someone else' in w:
            plain.append('shot %s mentions someone other than Leo and Mia (no other people or animals): rewrite that line' % k.group(1))
        else: plain.append(w)
    nums = '\n'.join('shot %d: %s' % (i + 1, str(x.get('say', ''))) for i, x in enumerate(s.get('shots') or []) if isinstance(x, dict))[:2500]
    return ('\n\nYOUR LAST DRAFT FAILED these checks: ' + '; '.join(plain) + '.\nIts lines, numbered:\n' + nums + '\nLast draft: ' + draft +
            '\nEDIT it: keep what works, fix ONLY those problems, and answer with the full JSON again.')


def valid(s):
    why = []
    sh = s.get('shots') or []
    # LENGTH, 2026-12-19. Owner asked on 2026-12-18 for 40 to 60 s Shorts. That change went into the DIALOGUE engine
    # (parked) and missed this one, the LIVE one. Measured on the two videos built since: 18 shots / 91 words = 33.6 s
    # (Dec 19) and 18 shots / 93 words = 34.4 s (Dec 18), so 0.37 s a word with the hook and the holds. 115 words is
    # about 42 s, 160 words about 59 s. Metric: video LENGTH in seconds (ffprobe on final.mp4), not views.
    # Was: 14 to 18 shots, 90 to 145 words (2026-12-16, "about 25 to 35 s").
    if not 18 <= len(sh) <= 26: why.append('%d shots' % len(sh))
    words = sum(len(str(x.get('say', '')).split()) for x in sh)
    if not 115 <= words <= 160: why.append('%d words' % words)
    for i, x in enumerate(sh):
        if len(str(x.get('say', '')).split()) > 16: why.append('shot %d too long' % (i + 1))
        if i > 0 and x.get('pic') == 'act' and len(str(x.get('act', ''))) < 25: why.append('shot %d has no acting' % (i + 1))
        if x.get('cam') not in ('push', 'pull', 'still', 'left', 'right', 'pushleo', 'pushmia', 'faces'): x['cam'] = 'push'
        if x.get('pic') not in ('close', 'master', 'act'): x['pic'] = 'act'
    if sh: sh[0]['pic'] = 'master'
    moves = ('skat', 'spin', 'crash', 'fell ', 'falls', 'fall ', 'throw', 'threw', 'chase', 'danc', 'slip', 'launch', 'lunge', 'jump', 'flew', 'flies', 'ran ', 'runs ', 'toppl', 'tumbl')
    for i, x in enumerate(sh):
        if any(m in ' ' + str(x.get('say', '')).lower() + ' ' for m in moves): why.append('shot %d needs movement' % (i + 1))
    others = ('child', 'kid ', 'kids', 'crowd', 'stranger', 'waiter', 'barista', 'everyone', 'people', 'dog', 'cat ', 'bird', 'passerby', 'audience', 'staff', 'boy ', 'girl ')
    for i, x in enumerate(sh):
        t = ' ' + str(x.get('say', '')).lower() + ' ' + str(x.get('act', '')).lower() + ' '
        if any(o in t for o in others): why.append('shot %d mentions someone else' % (i + 1))
    if len(str(s.get('master', ''))) < 60: why.append('no master picture')
    if not str(s.get('title', '')).strip(): why.append('no title')
    else:
        lo, hi = title_limits()
        if not lo <= title_words(s['title']) <= hi: why.append('title %d words' % title_words(s['title']))
    for w in ('laughter filled', 'echoed with', 'holiday spirit', 'everyone cheered'):
        if any(w in str(x.get('say', '')).lower() for x in sh): why.append('vague line: ' + w)
    return why


def gemini_json(system, prompt):
    """Gemini (free key) writes better comedy than the fallback models; llm.py is the fallback."""
    import os, urllib.request
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key: raise ValueError('no GEMINI_API_KEY')
    last = ''
    for model in ('gemini-2.5-flash', 'gemini-flash-latest', 'gemini-2.0-flash'):
        body = json.dumps({'systemInstruction': {'parts': [{'text': system}]}, 'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                           'generationConfig': {'temperature': 0.95, 'responseMimeType': 'application/json'}}).encode()
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                     {'Content-Type': 'application/json', 'x-goog-api-key': key})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=120))
            t = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'])
            print('story by', model, flush=True)
            return json.loads(re.search(r'\{.*\}', t, re.S).group(0))
        except Exception as e: last = '%s %s' % (model, str(e)[:80])
    raise ValueError(last)


def write(out):
    import os
    sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE)); import llm
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    hist = json.loads(HIST.read_text()) if HIST.is_file() else {'days': []}
    last = hist['days'][-30:]
    today = datetime.datetime.now(datetime.timezone.utc).astimezone(datetime.timezone(datetime.timedelta(hours=-6))).date()
    sid = os.environ.get('SB_ID') or today.strftime('%Y%m%d') + '-' + hashlib.sha1(str(datetime.datetime.now()).encode()).hexdigest()[:4]
    rnd = random.Random(sid)
    try:   # 2026-12-20 Ideas station: place weighted by the channel's own views per situation family (systems/doodles/stations/ideas/demand_radar.py)
        sys.path.insert(0, str(ROOT)); from systems.doodles.stations.ideas import demand_radar as _dr
        place = _dr.weighted_pick(PLACES, {d.get('place') for d in last}, rnd); print('IDEAS demand radar place:', place, '| family', _dr.family(place), flush=True)
    except Exception as _e:
        print('IDEAS demand radar off:', str(_e)[:80], flush=True); place = pick(PLACES, {d.get('place') for d in last}, rnd)
    kind = pick(KINDS, {d.get('kind') for d in last[-8:]}, rnd)
    cold = today.month in (11, 12, 1, 2, 3) and not any(w in place for w in ('beach', 'gym', 'kitchen', 'cafe', 'library', 'museum', 'hotel', 'store', 'shop', 'class', 'restaurant', 'theater', 'alley', 'laundromat', 'room', 'train', 'airport', 'rink'))
    fit = lambda o: (not any(w in o for w in WARM)) if cold else True   # 2026-12-15: no sundress in the snow
    leo = pick([o for o in OUTFITS['leo'] if fit(o)], {d.get('leo') for d in last[-6:]}, rnd)
    mia = pick([o for o in OUTFITS['mia'] if fit(o)], {d.get('mia') for d in last[-6:]}, rnd)
    recent = '; '.join('%s (%s)' % (d.get('title', ''), d.get('idea', '')) for d in last[-30:]) or 'none yet'
    try:   # 2026-12-20 Ideas station: a topic real viewers asked for (comment_ideas.py) is offered to the writer first
        _vt = _dr.viewer_topic()
        if _vt: recent += '. VIEWERS ASKED FOR (use it if it fits Leo and Mia): ' + _vt; print('IDEAS viewer topic:', _vt, flush=True)
    except Exception: pass
    import bank   # 2026-12-15: hand-written stories first (the free LLMs failed 4 tests), the LLM only when the bank is empty
    used = {d.get('bank') for d in hist['days']}
    nxt = next((b for b in bank.BANK if b['id'] not in used), None)
    smod, vrec = bank, {}
    try:   # 2026-12-20 10 PM CT owner: viral patterns LEAD while own views are thin (systems/doodles/stations/ideas/viral_bank.py)
        from systems.doodles.stations.ideas import viral_bank as _vb, viral_stories as _vs
        if _vb.viral_leads():
            vnx = _vb.next_story(hist['days'])
            if vnx:
                nxt, smod = vnx, _vs; vrec = {'viral': vnx['id'], 'pattern': _vb.source_of(vnx['id'])}
                _p = _vb.pattern(vrec['pattern']) or {}
                print('IDEAS viral pattern story', vnx['id'], '| pattern', vrec['pattern'], _p.get('name'), '| source views', (_p.get('source') or {}).get('views'), flush=True)
            elif not nxt:
                vid = _vb.next_idea(hist['days'])
                if vid:
                    place, kind = vid['place'], vid['kind']; vrec = {'viral': vid['id'], 'pattern': vid['pattern']}
                    print('IDEAS viral pattern idea', vid['id'], '| pattern', vid['pattern'], '|', place, '|', kind, flush=True)
        else: print('IDEAS own views lead (every storybook family has %d+ videos)' % _vb.OWN_VIEWS_AFTER, flush=True)
    except Exception as _e: print('IDEAS viral bank off:', str(_e)[:100], flush=True)
    sp = None
    try:   # 2026-12-20 B2 SERIES (systems/doodles/stations/script/series.py). OFF unless rules.yml series: on or DD_SERIES=1
        sys.path.insert(0, str(ROOT / 'systems' / 'doodles' / 'stations' / 'script')); import series as _series
        if _series.on():
            sp = _series.next_part(hist['days'], today, place)
            if sp:
                place, nxt, vrec = sp['id'], None, {}; recent += _series.writer_note(sp)
                print('SERIES part %d of %d | %s | problem: %s' % (sp['part'], sp['of'], sp['id'], sp.get('problem') or 'writer names it'), flush=True)
    except Exception as _e: print('SERIES off:', str(_e)[:100], flush=True); sp = None
    story, why, cands = None, [], []
    if nxt:
        hk = getattr(smod, 'HOOKS', {}).get(nxt['id'])
        more = bool(getattr(smod, 'MORE', {}).get(nxt['id']))   # 2026-12-16 owner "very short": more real beats, ~25 to 35 s
        src = smod.expand(nxt) if more else nxt['shots']
        story = {'title': hk[1] if hk else nxt['title'], 'hook': hk[0] if hk else '', 'extra': '' if more else (hk[2] if hk and len(hk) > 2 else ''), 'idea': nxt['id'], 'master': nxt['master'], 'caption': nxt['caption'],
                 'shots': [{'say': x['say'], 'pic': 'act' if x['act'] else 'master', 'act': bank.KEEP + (x['act'] or ''), 'cam': x['cam']} for x in src]}
        place, leo, mia, kind = nxt['place'], nxt['leo'], nxt['mia'], ('viral' if vrec.get('viral') == nxt['id'] else 'bank')
        print('BANK story', nxt['id'], flush=True)
    _fix = ''
    for attempt in range(0 if story else 8):
        ask = PROMPT.format(place=place, season=season(today), leo=leo, mia=mia, kind=kind, recent=recent[:3000]) + _fix
        try: s = gemini_json(SYSTEM, ask)
        except Exception as e:
            print('gemini:', str(e)[:100], flush=True)
            try: s = llm.json_call(SYSTEM, ask, temperature=0.9)
            except Exception as e2: why = [str(e2)[:120]]; continue
        why = valid(s)
        if not why:
            cands.append(s)
            if len(cands) == 3: break
            continue
        print('rewrite: ' + ', '.join(why), flush=True)
        _fix = retry_note(s, why)
    if not story and not cands: sys.exit('no valid story: ' + ', '.join(why))
    story = story or cands[0]
    if len(cands) > 1:
        try:
            listing = '\n\n'.join('STORY %d: %s\n%s' % (k + 1, c['title'], ' / '.join(x['say'] for x in c['shots'])) for k, c in enumerate(cands))
            j = llm.json_call('You are a strict comedy editor for short animated Shorts.', 'Pick the ONE story that is funniest, clearest to follow '
                              'from pictures, has a real twist that pays off the setup, and never contradicts itself. ' + listing +
                              '\nJSON: {"best": <number>, "why": ""}', temperature=0.2)
            story = cands[max(0, min(len(cands) - 1, int(j.get('best', 1)) - 1))]; print('JUDGE picked', story['title'], '|', str(j.get('why', ''))[:150])
        except Exception as e: print('judge skipped:', str(e)[:100])
    who = ("Leo (left: a young adult man in his twenties, curly dark hair, wearing %s) and Mia (right: a young adult woman in her twenties, short dark bob, wearing %s), the same faces as the reference" % (leo, mia))
    if sp:   # B2: the spoken pointer to the next part, and the running problem for parts 2 and 3
        sp['problem'] = sp.get('problem') or str(story.get('problem') or kind)[:80]
        sp['prev'] = ' '.join(str(x.get('say', '')) for x in story.get('shots') or [])[:900]   # 2026-12-21: the next part continues from this one
    jobs = [{'name': 'master', 'kind': 'scene', 'prompt': story['master'] + ' ' + who + '. Vertical picture.', 'w': 1088, 'h': 1920, 'seed': rnd.randint(1, 999), 'seeds': 1}]
    if story.get('close'):
        jobs.append({'name': 'close', 'kind': 'plate', 'prompt': story['close'] + ' Vertical picture.', 'w': 1088, 'h': 1920, 'seed': 5, 'seeds': 1})
    shots = []
    seen_props = {}   # prop noun -> colour, from the first act that names its colour (see prop_lock)
    for i, x in enumerate(story['shots']):
        if x['pic'] == 'close' and story.get('close'): still = 'close_0'
        elif x['pic'] == 'act' and x.get('act'):
            jobs.append({'name': 'a%02d' % i, 'kind': 'variant', 'prompt': x['act'] + prop_lock(x['act'], seen_props) + ' Leo keeps wearing %s and Mia keeps wearing %s. A prop described in a new state REPLACES its old state: never two copies of the same prop. Leo and Mia stay young adults, the same age and size. Nothing else changes.' % (leo, mia),
                         'src_out': 'master_0', 'w': 1088, 'h': 1920, 'seed': 31 + i, 'seeds': 1})
            still = 'a%02d_0' % i
        else: still = 'master_0'
        shots.append({'still': still, 'say': x['say'].strip(), 'cam': x['cam'], 'hold': 0.3})
    if str(story.get('extra') or '').strip() and len(shots) > 2:   # one more beat of real content before the punchline (about 20 s)
        shots.insert(len(shots) - 1, {'still': shots[-2]['still'], 'say': story['extra'].strip(), 'cam': 'faces', 'hold': 0.3})
    shots[0]['hold'] = 0.15; shots[-1]['hold'] = 1.0
    for x in shots[-2:]: x['pre'] = 0.3   # a beat of silence before the twist and the punchline (comic timing)
    if shots[-1]['cam'] in ('push', 'still'): shots[-1]['cam'] = 'faces'
    # 2026-12-16 punch pace: open with a flash-forward (the payoff picture + a tease line); the Short ends on that same
    # picture, so it loops. See make.py "PUNCH PACE".
    # OPENING LAB (studio idea A1, 2026-12-20): several opening lines are written and scored, the best one is used.
    # systems/doodles/stations/script/opening_lab.py. It can only keep or improve the writer's line, and any failure
    # leaves the writer's line in place, so it never stops a build.
    lab = None
    try:
        sys.path.insert(0, str(ROOT / 'systems' / 'doodles')); sys.path.insert(0, str(ROOT / 'systems' / 'doodles' / 'stations' / 'script'))
        import opening_lab, rules as sysrules

        def _ask(system, prompt):
            try: return gemini_json(system, prompt)
            except Exception: return llm.json_call(system, prompt, temperature=0.8)
        best, lab = opening_lab.run({**story, 'id': sid}, _ask, int(sysrules.load().get('opening_lab_candidates', 5)))
        if best: story['hook'] = best
        print('OPENING LAB', lab['by'], '| picked:', lab['picked'], '| total', lab.get('picked_total'), '| writer line:', lab.get('writer_line'), '| total', lab.get('writer_total'), '| ARM', lab.get('arm'), '| used:', lab.get('used'), flush=True)
        for c in lab['candidates']: print('  OPENING', c['total'], 'local', c['local'], 'judge', c['judge'], c['from'], '|', c['line'], flush=True)
    except Exception as e:
        print('OPENING LAB skipped:', str(e)[:120], flush=True)
    hook = str(story.get('hook') or '').strip() or 'Wait for the ending.'
    shots[-1]['frame'] = 'both'
    shots.insert(0, {'still': shots[-1]['still'], 'say': hook, 'cam': 'faces', 'frame': 'both', 'hold': 0.15})
    if sp: _series.finish(shots, sp)   # B2: 'Part N is next on Leo and Mia.' after the punchline
    prefix = json.loads((ROOT / 'doodles_engine' / 'cutout' / 'stills_jobs8.json').read_text())['prefix']
    prefix['scene'] = ("Keep these exact two characters from the reference picture: the same faces, eyes, hair and body size (Leo: curly dark hair; "
                       "Mia: short dark bob) and the same polished Pixar-style 3D animated look and soft cinematic light. Dress them in NEW clothes "
                       "as described below (not the hoodie and sweater from the reference). No logos, no brand marks, no readable text anywhere. "
                       "Put them in a new place: ")
    prefix['plate'] = prefix['plate'].rstrip() + ' No logos, no brand marks, no readable text. '
    prefix['variant'] = ("Keep this exact picture unchanged: the same camera, framing, place, props that are not mentioned, and light, the same two "
                         "characters at the same places and the same size, in the same clothes, the same polished Pixar-style 3D animated look. "
                         "No logos, no brand marks, no readable text. Change ONLY this, nothing else: ")
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    (JOBS_DIR / ('%s.json' % sid)).write_text(json.dumps({'prefix': prefix, 'jobs': jobs}, indent=1))
    def _ask_t(system, prompt):
        try: return gemini_json(system, prompt)
        except Exception: return llm.json_call(system, prompt, temperature=0.4)
    story['title'] = fit_title(story['title'], story, _ask_t)
    story['title'] = rule_title(story['title'], story, _ask_t)   # 2026-12-22: How/Why rule with the story in view (see rule_title)
    if sp: story['title'] = _series.mark(story['title'], sp)   # B2: added after the title fit, so the word limit never cuts it
    full = {'id': sid, 'title': story['title'], 'idea': story.get('idea', ''), 'caption': story.get('caption', ''), 'voice': 'af_heart', 'speed': 1.0, 'pace': 'punch',
            'place': place, 'kind': kind, 'leo': leo, 'mia': mia, 'shots': shots, 'raw': story, 'opening_lab': lab}
    (out / 'story.json').write_text(json.dumps(full, indent=1))
    _arm = {}
    try:   # HOLD BEAT arm (2026-12-20, A4 experiment 1): the same switch make.py uses, recorded for stations/learn/experiment.py
        sys.path.insert(0, str(ROOT / 'systems' / 'doodles' / 'stations' / 'build')); import hold as _hold
        _arm = {'hold': bool(_hold.on()), 'run': _hold.run_id()}
    except Exception: pass
    hist['days'].append({**{k: full[k] for k in ('id', 'title', 'idea', 'place', 'kind', 'leo', 'mia')}, **({'bank': nxt['id']} if nxt else {}), **vrec, **_arm, **({'series': sp} if sp else {})})
    HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps(hist, indent=1))
    print('STORY', sid, '|', story['title'], '|', place, '|', kind, '|', len(shots), 'shots,', len(jobs), 'stills')
    print('SB_ID=' + sid)


def check(out, stills):
    s = json.loads((Path(out) / 'story.json').read_text())
    miss = [x['still'] for x in s['shots'] if not (Path(stills) / (x['still'] + '.png')).is_file()]
    for x in s['shots']:   # a missing acting still falls back to the master picture rather than failing the day
        if x['still'] in miss and (Path(stills) / 'master_0.png').is_file(): x['still'] = 'master_0'
    (Path(out) / 'story.json').write_text(json.dumps(s, indent=1))
    if not (Path(stills) / 'master_0.png').is_file(): sys.exit('no master picture')
    print('stills ok, %d fell back to the master' % len(miss))


def probe_seconds(video):
    import subprocess
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(video)], capture_output=True, text=True).stdout or 0)


def pack(out, video):
    import shutil, subprocess, zipfile
    s = json.loads((Path(out) / 'story.json').read_text())
    dur = probe_seconds(video)
    # 2026-12-27: a video a little over the 59 s stop is played a little faster so it fits, never thrown away. Run 52087308435 took
    # five hours (second machine) and was refused here for 59.2 s, 0.2 s over. Only up to 62 s (at most 5.5 percent faster, to 58.8 s);
    # anything longer is a real fault and still stops. DOODLES_FIT_LENGTH=0 gives the old stop back.
    if 59 < dur <= 62 and os.environ.get('DOODLES_FIT_LENGTH', '1') != '0':
        k = dur / 58.8; tmp = str(Path(video).with_suffix('.fit.mp4'))
        r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', video, '-filter_complex', f'[0:v]setpts=PTS/{k:.5f}[v];[0:a]atempo={k:.5f}[a]',
                            '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], capture_output=True, text=True)
        if r.returncode == 0 and Path(tmp).is_file():
            was = dur; shutil.move(tmp, video); dur = probe_seconds(video)
            print('LENGTH FIT: %.1f s was over 59 s, played %.1f percent faster, now %.1f s' % (was, (k - 1) * 100, dur))
        else: print('LENGTH FIT failed:', (r.stderr or '')[-300:])
    if not 12 <= dur <= 59: sys.exit('bad length %.1f s' % dur)
    title = re.sub(r'\s+', ' ', s['title']).strip()
    if '| Leo & Mia' not in title: title = title[:70] + ' | Leo & Mia'
    d = Path(out) / 'pack'; d.mkdir(exist_ok=True)
    shutil.copy(video, d / 'final.mp4')
    (d / 'POST_THIS.txt').write_text(title + '\n\n' + s.get('caption', '').strip() + '\n')
    (d / 'STYLE.txt').write_text('creative')
    # 2026-12-26: which machine drew the pictures goes on the review card (stills_machine.py writes the record). A video
    # with pictures from the second machine (the runner's CPU) is not auto-approved while rules.yml says
    # stills_second_machine_review: owner; review_publish.py reads SECOND_MACHINE_REVIEW.txt like VOICE_FALLBACK.txt.
    rec = Path(os.environ.get('DOODLES_MACHINE_FILE') or Path(out) / 'STILLS_MACHINE.txt')
    if rec.is_file():
        import stills_machine as _sm
        (d / 'STILLS_MACHINE.txt').write_text(_sm.summary(rec.read_text()) + '\n')
        if _sm.owner_must_look(rec.read_text(), _sm.rules().get('stills_second_machine_review')):
            (d / 'SECOND_MACHINE_REVIEW.txt').write_text('pictures drawn by the second machine\n')
    z = Path(out) / ('sb-%s.zip' % s['id'])
    with zipfile.ZipFile(z, 'w') as f:
        for p in d.iterdir(): f.write(p, p.name)
    print('PACK', z, '%.1f s' % dur, title)



# 2026-12-21 (donut video 20261221-9ba6): every acting still is drawn fresh from the master picture, so a prop named with
# its colour once ("a big open pink box") and later only as "the open box" came back BROWN from a14 on. A prop that was
# given a colour keeps it: each later picture that names it is told its colour again. Food is left out on purpose
# (a pink donut and a plain donut are different donuts, not one prop).
PROP_COLOURS = ('pink', 'red', 'blue', 'green', 'yellow', 'white', 'black', 'brown', 'purple', 'orange', 'golden', 'silver', 'grey', 'gray')
PROP_NOUNS = ('box', 'bag', 'cup', 'mug', 'hat', 'umbrella', 'notepad', 'purse', 'tray', 'backpack', 'suitcase', 'basket', 'jar', 'bottle', 'scarf', 'phone')


def prop_lock(act, seen):
    import re as _re
    low = act.lower(); add = []
    for m in _re.finditer(r'\b(%s)\s+(?:[a-z]+\s+){0,2}?(%s)\b' % ('|'.join(PROP_COLOURS), '|'.join(PROP_NOUNS)), low):
        seen.setdefault(m.group(2), m.group(1))
    for noun, col in seen.items():
        if _re.search(r'\b%s\b' % noun, low) and not _re.search(r'\b%s\s+(?:[a-z]+\s+){0,2}?%s\b' % (col, noun), low):
            add.append('the %s is %s, the same %s as before' % (noun, col, noun))
    return (' Props keep their colours: ' + '; '.join(add) + '.') if add else ''


if __name__ == '__main__':
    {'write': write, 'check': check, 'pack': pack}[sys.argv[1]](*sys.argv[2:])
