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
import json, re, sys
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
    t = re.sub(r'[^\w\s\'-]', '', str(story.get('public_title') or story.get('hook') or '')).strip()
    t = re.sub(r'^(Why|How)\s+', '', t)
    words = t.split()
    if len(words) > 5: t = ' '.join(words[:5])
    return t.title() if t else 'MindLore'


def score(scene, text):
    return len(re.findall(KEYS[scene], text.lower()))


def plan(story):
    nar = ' '.join(s.get('narration', '') for s in story.get('sections', [])) or story.get('narration', '')
    sents = sentences(nar)
    if not sents: raise ValueError('empty narration')
    lines = [{'id': 's%02d' % (i + 1), 'text': t} for i, t in enumerate(sents)]
    ids = [ln['id'] for ln in lines]; n = len(ids)
    slots = {}
    if n == 1:
        slots.update(l01=[ids[0]], l02=[ids[0]], l10=[ids[0]], l11=[ids[0]])
        order, tags = ['stage', 'finale'], {ids[0]: 'stage'}
        return _cfg(story, lines, slots, ['stage'], tags)
    # hook + twist on the stage, the last line in the finale
    slots['l01'] = [ids[0]]; slots['l02'] = [ids[1]] if n >= 4 else [ids[0]]
    # 2026-12-14 review of the first test: two lines on the finale stage held one picture for 10 s. Only the last line
    # plays the finale now; the line before it gets its own middle scene.
    slots['l10'] = slots['l11'] = [ids[-1]]
    middle = ids[2:-1] if n >= 4 else ids[1:-1]
    tags = {ids[0]: 'stage'}
    if n >= 4: tags[ids[1]] = 'stage'
    order, used, cur = ['stage'], set(), None
    text = {ln['id']: ln['text'] for ln in lines}
    for lid in middle:
        free = [k for k in MIDDLE if k not in used]
        if free:
            best = max(free, key=lambda k: (score(k, text[lid]), -PRIOR.index(k)))
            used.add(best); order.append(best); cur = best; tags[lid] = best
            for key in _slot_keys(best):
                slots[key] = [lid]
        else:   # more lines than scenes: the line rides with the scene before it
            last = _slot_keys(cur)[-1]; slots[last].append(lid); tags[lid] = cur
    order.append('finale')
    for lid in slots['l10'] + slots['l11']: tags[lid] = 'finale'
    return _cfg(story, lines, slots, order, tags)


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
