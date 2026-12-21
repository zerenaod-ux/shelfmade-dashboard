"""Daily MindLore story -> creative render plan (owner yes 2026-12-14, 7:26 PM CT).

Turns a daily story script (story-shorts/mindlore/<id>.json, written by story_short.py) into the lines.json format
that mindlore_creative/render.py and voice_edge.py read: one line per sentence, a beat tag per line, and the
slots each scene acts out. No AI call and no new facts: the narration is used word for word.

Scenes (render.py SCENE_SLOTS):
  stage   (l01 hook, l02 the twist)     Mo alone and nervous under a spotlight, then a crowd pops in
  lab65   (l03)  a study: year stamp (only if the line says a year), a before/after chart, a magnifier
  watched (l04)  Mo runs, watching eyes pop open, a speed dial climbs
  gearup  (l05)  the brain shifts into a higher gear
  scanner (l06, l07) a brain scanner, a threat, then a calming hand
  alarm   (l08)  the brain's alarm turned down with a volume knob
  storm   (l09)  a storm cloud over Mo splits into small ones
  finale  (l10 = l11 = the last line) threads of light into Mo's heart; loops back to frame 1
Usage: python mindlore_creative/plan.py <story.json> <out_lines.json>
"""
import json, os, re, sys
from pathlib import Path

VOICE = {"name": "en-US-JennyNeural", "rate": "+12%", "pitch": "+3Hz"}   # the same voice as the test and ml2d.py
MIDDLE = ['lab65', 'watched', 'gearup', 'scanner', 'alarm', 'storm']
KEYS = {   # beat tag words (lower case stems)
    'lab65': r'\b(1[5-9]\d\d|20[0-4]\d)\b|stud|research|scientist|psycholog|experiment|found|showed|discover|test|survey|percent|data|report|noted|observ',
    'watched': r'fast|speed|quick|rush|race|run|hurr|deadline|time|heart|pound|beat|pulse|clock|minute|second|watch|stare|eyes|seen',
    'gearup': r'brain|mind|think|thought|memor|focus|attention|learn|idea|neuron|gear|habit|decid|choice|creativ|dream',
    'scanner': r'scan|mri|brain activ|measur|wired|lab|volunteer|participant|signal|body|skin|blood|flush|blush|sweat|cheek|face',
    'alarm': r'alarm|stress|anxi|threat|danger|calm|quiet|nervous|panic|cortisol|adrenal|warning|protect|alert|tense',
    'storm': r'fear|sad|bad|worr|pain|shame|embarrass|guilt|lonel|hurt|cry|anger|angry|dark|storm|heavy|share|smaller',
}
PRIOR = ['lab65', 'gearup', 'alarm', 'watched', 'storm', 'scanner']   # fallback order when no tag word matches


def sentences(text):
    text = re.sub(r'\s+', ' ', str(text)).strip()
    parts = [p.strip() for p in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"“])', text) if p.strip()]
    out = []
    for p in parts:   # very short bits ("That's it.") ride with the next sentence so every scene has time to land
        if out and len(out[-1].split()) < 4:
            out[-1] = out[-1] + ' ' + p
        else:
            out.append(p)
    if len(out) > 1 and len(out[-1].split()) < 4:
        out[-2] = out[-2] + ' ' + out.pop()
    return out


def short_title(story):
    # 2026-12-20 B2 series (test mltest-creative-20261221-0123): "The Persuasion Secret: How Tiny Asks Win Big (Part 1/3)" became the chip
    # "Persuasion Secret How Tiny Asks 13". A series chip is now the claim after the colon plus "Part 1 of 3".
    raw = str(story.get('public_title') or story.get('hook') or '')
    m = re.search(r'\(Part (\d+)/(\d+)\)', raw)
    if m:
        claim = raw[:m.start()].split(':', 1)[-1]
        return short_title({'public_title': claim}) + ' Part %s of %s' % (m.group(1), m.group(2))
    t = re.sub(r'[^\w\s\'-]', '', raw).strip()
    t = re.sub(r'^(Why|How)\s+', '', t)
    words = t.split()
    small = {'a', 'an', 'the', 'you', 'your', 'are', 'is', 'do', 'does', 'so', 'just', 'really'}
    while len(words) > 6 and any(w.lower() in small for w in words):   # v3.2: drop small words first, keep the topic noun
        for i in range(len(words) - 1, -1, -1):
            if words[i].lower() in small: del words[i]; break
    words = words[:5] + words[-1:] if len(words) > 6 else words   # keep the last word: it is usually the topic
    # capitalise each word but keep units and acronyms as written (3 pm, ADHD)
    return ' '.join(w if (w.isupper() or w.lower() in ('pm', 'am') or w[:1].isdigit()) else w[:1].upper() + w[1:] for w in words) or 'MindLore'


def score(scene, text):
    return len(re.findall(KEYS[scene], text.lower()))


def split_hook(text, limit=10):
    """The opening stage holds at most 3 to 4 s (owner rule 2026-12-14): a hook longer than `limit` words is split into
    two quick shots at a comma or before a joining word near the middle (else at the middle)."""
    w = text.split()
    if len(w) <= limit: return [text]
    mid = len(w) / 2; best = None
    for i in range(4, len(w) - 2):   # never a 2-3 word first shot ('You think you')
        cut = w[i - 1].endswith(',') or w[i].lower().strip(',') in ('that', 'when', 'because', 'only', 'but', 'and', 'if', 'while', 'before', 'after', 'whenever')
        if cut and (best is None or abs(i - mid) < abs(best - mid)): best = i
    if best is None or abs(best - mid) > len(w) * 0.3: best = max(4, int(round(mid)))
    return [' '.join(w[:best]), ' '.join(w[best:])]


def plan(story):
    nar = ' '.join(s.get('narration', '') for s in story.get('sections', [])) or story.get('narration', '')
    sents = sentences(nar)
    if not sents: raise ValueError('empty narration')
    hook = split_hook(sents[0])
    parts = hook + sents[1:]
    lines = [{'id': 's%02d' % (i + 1), 'text': t} for i, t in enumerate(parts)]
    ids = [ln['id'] for ln in lines]
    icon = icon_for(story)
    # stage: the hook's first shot only (3 to 4 s); topic: the hook's second shot (if split) + the twist;
    # finale: the last line; the lines between get one middle scene each.
    h = len(hook); rest = ids[h:]
    slots = {'l01': [ids[0]], 'l02': [ids[0]]}
    tags = {ids[0]: 'stage'}
    order = ['stage']
    acts0 = acts_on(story)
    tl = ids[1:h] + (rest[:1] if (len(rest) >= 2 and not acts0) else [])   # act scenes: the twist line gets its own act scene
    if tl:
        slots['lt'] = tl; order.append('topic')
        for lid in tl: tags[lid] = 'topic'
    rest = rest[1:] if (len(rest) >= 2 and not acts0) else rest
    last = rest[-1] if rest else (tl[-1] if tl else ids[0])
    slots['l10'] = slots['l11'] = [last]; tags[last] = 'finale'
    middle = rest[:-1]
    used, cur = set(), None
    text = {ln['id']: ln['text'] for ln in lines}
    acts = acts_on(story)   # 2026-12-20 ACT SCENES: each middle sentence drawn from its OWN objects (see acts_on)
    act_n = 0; cfg_acts = []
    if acts:
        sys.path.insert(0, str(Path(__file__).resolve().parent)); from render import act_icons, set_icon_skip
        set_icon_skip(story.get('vtest') if look_v4(story) else '')
    prev = ()
    for lid in middle:
        ic = act_icons(text[lid], avoid=prev) if acts else []
        if acts and not ic and act_fraction_ok(text[lid]): ic = [(icon, '')]
        if acts and not ic:   # no object in this sentence: it rides with the scene before (acts on never uses the generic set)
            if cfg_acts: slots[cfg_acts[-1]['slot']].append(lid); tags[lid] = cfg_acts[-1]['scene']; continue
            ic = [(icon, '')]   # first middle sentence with no object: the story's own topic object
        if ic:
            prev = tuple(x[0] for x in ic)
            act_n += 1; key = 'act%d' % act_n; slot = 'a%d' % act_n
            slots[slot] = [lid]; order.append(key); tags[lid] = key; cur = None
            from render import act_fraction
            fr = act_fraction(text[lid])
            if fr: ic = [x for x in ic if x[0] != 'chart'] or [(icon, '')]   # the crowd already shows the share
            cfg_acts.append(dict({'scene': key, 'slot': slot, 'icons': [list(x) for x in ic]}, **({'fraction': list(fr)} if fr else {})))
            continue
        if cur and cur.startswith('act'):   # a line with no object after an act scene gets its own generic scene
            cur = None
        free = [k for k in MIDDLE if k not in used]
        if free:
            best = max(free, key=lambda k: (score(k, text[lid]), -PRIOR.index(k)))
            used.add(best); order.append(best); cur = best; tags[lid] = best
            for key in _slot_keys(best):
                slots[key] = [lid]
        elif cur:   # more lines than scenes: the line rides with the scene before it
            k = _slot_keys(cur)[-1]; slots[k].append(lid); tags[lid] = cur
        elif cfg_acts:   # rides with the last act scene
            slots[cfg_acts[-1]['slot']].append(lid); tags[lid] = cfg_acts[-1]['scene']
    if last != ids[0] or len(ids) == 1: order.append('finale')
    cfg = _cfg(story, lines, slots, order, tags); cfg['icon'] = icon
    if cfg_acts: cfg['acts'] = cfg_acts
    # look v4 (2026-12-20): hook words on screen, fact chips, depth. Test only until the owner approves it:
    # on with env ML_LOOK=v4 or "look": "v4" in the story file.
    if look_v4(story):
        cfg['look'] = 'v4'; cfg['hook'] = {'ids': ids[:h], 'form': hook_form(sents[0])}
        cfg['chips'] = fact_chips(story, lines, set(ids[:h]) | {last})
    # VIEWER TEST opener (2026-12-21, A/B arm; systems/mindlore/stations/script/viewer_test.py): the story carries
    # "vtest": "<effect>". The hook is the test, the next sentence is the reveal; render.py draws the test card under the
    # hook from frame 1 and keeps both until the reveal sentence ends. No struck-belief stamp: form 'test'.
    if cfg.get('look') == 'v4' and story.get('vtest') and len(ids) > h:
        cfg['vtest'] = {'key': str(story['vtest']), 'reveal': ids[h]}; cfg['hook']['form'] = 'test'
        cfg['chips'] = [c for c in cfg['chips'] if c.get('line') != ids[h]]
    # HOLD BEAT (2026-12-20, idea A4 experiment 1 for MindLore): the leaving map (run 50684899952, 39 Shorts, metric
    # audienceWatchRatio) showed 95% still watching at 3 s, 12% at the end, biggest falls 4.5 to 9 s: viewers stay
    # through the hook and leave right after it. So from about 4 s to 9.5 s a small pill at the bottom promises the
    # answer, with a bar that fills toward the moment the last line (the answer) starts, and pops THE ANSWER there.
    # Words are fixed (nothing new is claimed). Switch: hold_on() below.
    if cfg.get('look') == 'v4' and hold_on():
        form = cfg.get('hook', {}).get('form') or hook_form(sents[0])   # the words match the hook: a struck belief, a question, or a plain scene
        ask = {'myth': "See why that's wrong", 'question': 'Stay for the answer', 'test': 'See why your brain does this'}.get(form, 'Stay for the twist')
        cfg['hold'] = {'ask': ask, 'pay': {'myth': 'HERE IS WHY'}.get(form, 'THE ANSWER'), 't0': 4.2, 't1': 9.6, 'pay_line': last}
    # D6 MOTION KITS (2026-12-20): an animated explanation (brain, memory, habit loop, social mirror) replaces the object
    # row of one act scene whose sentence names the idea. Switch: kits_on() below.
    if cfg.get('look') == 'v4' and kits_on(): cfg['kits'] = True
    # the hook's two shots are one sentence: keep the pause between them very short
    if h == 2: cfg['gaps'][0] = 0.08
    return cfg


def kits_on():
    """MOTION KITS switch. systems/mindlore/rules.yml motion_kits: on or off. ML_KITS=1/0 forces it for a test run."""
    if os.environ.get('ML_KITS', '') == '0': return False
    if os.environ.get('ML_KITS', '') == '1': return True
    try:
        sp = Path(__file__).resolve().parents[1] / 'systems' / 'mindlore'
        if str(sp) not in sys.path: sys.path.insert(0, str(sp))
        import rules as _mr
        return str(_mr.load().get('motion_kits', 'off')).lower() == 'on'
    except Exception:
        return False


def hold_on():
    """HOLD BEAT switch. systems/mindlore/rules.yml hold_beat: on, off, or run_parity (on for builds whose GitHub run id
    is odd, so the daily builds split into two arms for the weekly experiment). ML_HOLD=1/0 forces it for a test run."""
    if os.environ.get('ML_HOLD', '') == '0': return False
    if os.environ.get('ML_HOLD', '') == '1': return True
    try:
        sp = Path(__file__).resolve().parents[1] / 'systems' / 'mindlore'
        if str(sp) not in sys.path: sys.path.insert(0, str(sp))
        import rules as _mr
        v = str(_mr.load().get('hold_beat', 'off')).lower()
        if v == 'run_parity':
            rid = os.environ.get('GITHUB_RUN_ID', '')
            return rid.isdigit() and int(rid) % 2 == 1
        return v == 'on'
    except Exception:
        return False


def look_v4(story):
    """v4 is on for a test build (env ML_LOOK=v4), for one story ("look": "v4") or daily once the owner approves
    the style card (publish/style-approvals.json "mindlore_v4": approve) or publish/guard.json says {"mindlore_look": "v4"}.
    Back to the old look: publish/guard.json {"mindlore_look": "creative"} is NOT enough after an approval; remove the
    approval entry or set its decision to "skip" (see studio-private mindlore/HANDBOOK.md)."""
    if os.environ.get('ML_LOOK', '') == 'v4' or story.get('look') == 'v4' or acts_on(story): return True   # v5 = v4 + act scenes
    pub = Path(__file__).resolve().parents[1] / 'publish'
    try:
        if json.loads((pub / 'guard.json').read_text()).get('mindlore_look') == 'v4': return True
    except Exception: pass
    try:   # the owner's Approve on the style card (review_decide.py writes it) switches the daily look by itself
        return json.loads((pub / 'style-approvals.json').read_text()).get('mindlore_v4', {}).get('decision') == 'approve'
    except Exception: return False


def act_fraction_ok(s):
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from render import act_fraction
    return act_fraction(s) is not None


def acts_on(story):
    """ACT SCENES (2026-12-20, MindLore helper): the middle scenes used to be the same six for every topic (eyes, gears, scanner,
    alarm, storm cloud), which is why the v4 test scored 8 of 10. With acts on, every middle sentence that names an object gets
    its own scene: those objects drawn with the light pen at the moment each is said, Mo reacting beside them. A sentence with
    no object keeps a generic scene. On for a test (env ML_ACT=1 or "act": true in the story), or daily once the owner approves
    the v5 style card (publish/style-approvals.json "mindlore_v5": approve) or publish/guard.json {"mindlore_act": "on"}."""
    if os.environ.get('ML_ACT', '') == '1' or story.get('act') is True: return True
    pub = Path(__file__).resolve().parents[1] / 'publish'
    try:
        if json.loads((pub / 'guard.json').read_text()).get('mindlore_act') == 'on': return True
    except Exception: pass
    try: return json.loads((pub / 'style-approvals.json').read_text()).get('mindlore_v5', {}).get('decision') == 'approve'
    except Exception: return False


def hook_form(hook):
    """How the first sentence opens (look v4 picks the stamp from it; the Learn station compares the forms later)."""
    h = str(hook).strip(); low = h.lower()
    if re.match(r'you (think|believe|assume|were told)', low): return 'myth'
    if h.endswith('?'): return 'question'
    if re.search(r'\d', ' '.join(h.split()[:4])): return 'number'
    return 'scene'


_TRAIL = set('a an the of to in on at for and or but is are was were be it its this that with from by as than who which when after before during about per while if so because'.split())


def fact_chips(story, lines, skip):
    """Look v4: every percent, number and year the narration says, with where it is said (line, word number). A year
    carries who found it, taken from the script's own claims. Nothing is added that the script does not state."""
    who = {str(c.get('year', '')).strip(): str(c.get('who', '')).strip() for c in story.get('claims') or [] if c.get('who')}
    out = []
    for ln in lines:
        if ln['id'] in skip: continue
        toks = ln['text'].split(); n = len(toks)
        for i, tok in enumerate(toks):
            core = tok.strip('()[]"“”\'’.,;:!?')
            nxt = toks[i + 1].strip('.,;:!?').lower() if i + 1 < n else ''
            m = re.fullmatch(r'(\d+(?:\.\d+)?)%', core)
            if m or (re.fullmatch(r'\d+(?:\.\d+)?', core) and nxt == 'percent'):
                v = float(m.group(1) if m else core); kind, text_, j = 'pct', ('%g%%' % v), i + (1 if m else 2)
            elif re.fullmatch(r'1[5-9]\d\d|20[0-4]\d', core):
                out.append({'line': ln['id'], 'tok': i, 'n': n, 'kind': 'year', 'text': core, 'value': None, 'label': who.get(core, '')}); continue
            elif re.fullmatch(r'\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?', core) and float(core.replace(',', '')) >= 2:
                v = float(core.replace(',', '')); kind, text_, j = 'num', core, i + 1
            else:
                continue
            lab = []
            for t in toks[j:j + 3]:
                lab.append(t.strip('()"“”.,;:!?'))
                if t[-1:] in '.,;:!?': break
            while lab and lab[-1].lower() in _TRAIL: lab.pop()
            out.append({'line': ln['id'], 'tok': i, 'n': n, 'kind': kind, 'text': text_, 'value': (int(v) if v == int(v) else v), 'label': ' '.join(lab)})
    return out


def icon_for(story):
    if story.get('icon'): return story['icon']   # 2026-12-20: a script may name its topic object (the drop did not say "ice water")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from render import pick_icon
    return pick_icon(story.get('public_title', ''), story.get('hook', ''), story.get('theme', ''),
                     ' '.join(s.get('narration', '') for s in story.get('sections', [])))


def _slot_keys(scene):
    return {'lab65': ['l03'], 'watched': ['l04'], 'gearup': ['l05'], 'scanner': ['l06', 'l07'], 'alarm': ['l08'], 'storm': ['l09']}[scene]


def _cfg(story, lines, slots, order, tags):
    for ln in lines: ln['beat'] = tags.get(ln['id'], '')
    ids = [ln['id'] for ln in lines]; first = {v[0] for v in slots.values()}
    gaps = [(0.5 if (i + 1 < len(ids) and ids[i + 1] in first) else 0.3) for i in range(len(ids))]; gaps[-1] = 0.0
    return {'title': short_title(story), 'voice': VOICE, 'lines': lines, 'slots': slots, 'order': order, 'gaps': gaps,
            'source': story.get('book_id', '')}


if __name__ == '__main__':
    cfg = plan(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
    print(cfg['title'], '|', ' > '.join(cfg['order']), '|', len(cfg['lines']), 'lines')
