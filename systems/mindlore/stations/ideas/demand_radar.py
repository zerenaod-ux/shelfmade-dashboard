"""MindLore DEMAND RADAR (idea A6 for MindLore, built 2026-12-20). Station: Ideas.

What it changes: story_short.pick_theme used to take a RANDOM theme from the unused THEMES list (the "you" lane and the
fallback). Now it takes a WEIGHTED random theme: themes in a topic family that MindLore's own viewers watched more are
picked more often. It never picks deterministically (variety rule, owner 2026-12-20) and it never removes a family:
the weakest family keeps a floor weight, so new ground is still tried.

Metric: YouTube VIEWS per Short, data/analytics/mindlore.json (collected by analytics.yml). Only public Shorts (duration
under about 1 minute) published 2026-11-15 or later and at least 3 days old count. Each Short and each theme gets a
FAMILY from title keywords. Score = the family's median views pulled toward the channel median with K=2 pseudo-Shorts,
so one hit does not decide. Measured 2026-12-20: 57 Shorts, channel median 56 views.
Honest limits: few Shorts per family, views also depend on the hour and the title.
Run: python systems/mindlore/stations/ideas/demand_radar.py [--write]"""
import datetime, json, re, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
K = 2.0
ERA_START = '2026-11-15'
MIN_AGE_DAYS = 3
FLOOR = 0.35          # the weakest family still gets this share of the strongest family's weight
FAMILIES = [   # first match wins
    ('music and sound', ('song', 'music', 'hum', 'sound', 'voice', 'noise', 'tune', 'ring', 'quiet', 'laugh')),
    ('sleep and energy', ('sleep', 'awake', 'nap', 'tired', 'wind', 'alarm', 'dream', 'yawn', 'exhaust', 'slump', 'rain')),
    ('body reactions', ('chest', 'freeze', 'cheek', 'stomach', 'goosebump', 'heart', 'hiccup', 'dizzy', 'tickle', 'breath', 'blush', 'sweat', 'cold water', 'shiver')),
    ('memory and senses', ('memor', 'smell', 'scent', 'forget', 'remember', 'deja', 'déjà', 'walked into', 'face', 'cloud')),
    ('food and eating', ('food', 'eat', 'bite', 'sugar', 'hungry', 'fridge', 'meal', 'lunch', 'snack', 'taste')),
    ('other people', ('stranger', 'crowd', 'friend', 'smile', 'glare', 'stare', 'copy', 'group', 'kind', 'altruis', 'gift', 'trust', 'watched', 'kids', 'people')),
    ('self and choice', ('name', 'initial', 'choice', 'pick', 'option', 'money', 'cash', 'buy', 'yes', 'guilt', 'doubt', 'blame', 'decide')),
    ('habits and focus', ('phone', 'desk', 'list', 'deadline', 'fidget', 'busy', 'shower', 'wander', 'rewatch', 'avoid', 'focus', 'concentrat')),
    ('feelings', ('sad', 'cry', 'joy', 'fear', 'stress', 'worr', 'anger', 'embarrass', 'insult', 'bad', 'mood', 'brave', 'calm', 'pet')),
]


def family(text):
    t = ' %s ' % re.sub(r'[^\w\s\'-]', ' ', str(text or '')).lower()
    for name, words in FAMILIES:
        if any(w in t for w in words): return name
    return 'other'


def _shorts(videos, today):
    out = []
    for v in videos:
        d = str(v.get('duration', ''))
        if v.get('privacy') != 'public' or not re.match(r'^PT(\d+S|1M|1M\d+S)$', d): continue
        pub = str(v.get('published', ''))[:10]
        if pub < ERA_START: continue
        try:
            if (today - datetime.date.fromisoformat(pub)).days < MIN_AGE_DAYS: continue
        except ValueError: continue
        out.append(v)
    return out


def scores(videos, today=None):
    today = today or datetime.date.today()
    s = _shorts(videos, today)
    if not s: return {}, 0, 0
    med = statistics.median(int(v.get('views', 0)) for v in s)
    by = {}
    for v in s: by.setdefault(family(v.get('title')), []).append(int(v.get('views', 0)))
    out = {}
    for name, vs in by.items():
        out[name] = {'n': len(vs), 'median': statistics.median(vs), 'score': (statistics.median(vs) * len(vs) + med * K) / (len(vs) + K)}
    return out, med, len(s)


def weights(sc, med):
    """Weight per family for a weighted random pick; unknown families get the channel median; floor keeps variety."""
    if not sc: return {}
    top = max(x['score'] for x in sc.values()) or 1.0
    w = {name: max(FLOOR, x['score'] / top) for name, x in sc.items()}
    w['_unknown'] = max(FLOOR, (med or 0) / top)
    return w


def weight_of(theme, w):
    if not w: return 1.0
    return w.get(family(theme), w.get('_unknown', 1.0))


def load_weights(root=ROOT):
    """Weights from the saved radar file, or {} (then picks stay plain random)."""
    try:
        d = json.loads((root / 'data/mindlore/demand-radar.json').read_text())
        return d.get('weights') or {}
    except Exception:
        return {}


def main(argv):
    videos = json.loads((ROOT / 'data/analytics/mindlore.json').read_text()).get('videos', [])
    sc, med, n = scores(videos)
    w = weights(sc, med)
    rep = {'read_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'metric': 'YouTube views per Short',
           'shorts': n, 'channel_median_views': med, 'families': dict(sorted(sc.items(), key=lambda kv: -kv[1]['score'])), 'weights': w}
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    if '--write' in argv:
        (ROOT / 'data/mindlore/demand-radar.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
