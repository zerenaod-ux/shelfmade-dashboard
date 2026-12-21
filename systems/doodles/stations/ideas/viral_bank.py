"""Doodles VIRAL PATTERN BANK (Ideas station, owner 2026-12-20 10:01 PM CT).

Owner: "It doesn't make sense to use at this time its own viewed video because it doesn't have... use or copy others'
story and make in ourselves much better and creative way." So, while Doodles' own numbers are thin, the story pick is led
by the patterns of other channels' viral kids/story Shorts, and our own views take over as they grow.

What is taken from a viral Short: only its PATTERN (situation type, twist shape, feeling, pacing, why it hooks). Never its
script, characters, jokes, names, pictures or sound (copyright and YouTube's reused-content rule). Sources come from
data/doodles/viral_patterns.json, which viral_scan.py refreshes daily in analytics.yml (YouTube search, Shorts with 20k+
views in the last 45 days). The 2026-12-20 scan read 12 Shorts with 1.3M to 11.7M VIEWS each.

SWITCH RULE (written 2026-12-20): viral patterns lead while no situation family in data/doodles/demand-radar.json has
30 or more public videos at least 3 days old (on 2026-12-20 the biggest family had 60 videos in "other", the old
psychology titles, which do not count; the storybook families had 1 to 4). From the day a family reaches 30, the demand
radar's own-view weighting is trusted for that family and viral_leads() turns off once every family the storybook uses
has 30. Until then: hand-written viral-pattern stories first (viral_stories.py), then the hand-written bank, then the LLM
writer seeded with the next IDEA below.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OWN_VIEWS_AFTER = 30          # videos per family before the channel's own views are trusted for that family
STORYBOOK_FAMILIES = ('food', 'school', 'sports', 'travel', 'home', 'shopping', 'holiday', 'nature', 'fun', 'social')

# Each pattern: the source it was read from (title and views as the scan saw them, for the record), why it hooks, and the
# beat shape. Our stories reuse the beat shape with a new situation and our own twist.
PATTERNS = [
    {'id': 'P1', 'name': 'the search for a lost thing goes wrong',
     'source': {'title': "MOM'S SEARCH FOR A HAIR TIE GOES WRONG", 'views': 11673984},
     'hook': 'everyone has torn a room apart for something small; the viewer guesses where it is before the character does',
     'beats': 'panic, search gets bigger and messier, a calm person suggests the obvious, it is there, a second surprise'},
    {'id': 'P2', 'name': "can't decide on a simple choice",
     'source': {'title': "Dessa Can't Decide!", 'views': 10343406},
     'hook': 'tiny stakes, huge drama; the viewer shouts the answer at the screen',
     'beats': 'options one by one, asks for help, time passes, someone forces a solution, the choice is the most boring one'},
    {'id': 'P3', 'name': 'the calm friend in the middle of chaos',
     'source': {'title': 'The nonchalant friend.', 'views': 8081722},
     'hook': 'contrast between panic and calm; the calm one becomes the hero',
     'beats': 'one panics, the other ignores it, solves it in seconds, then the roles swap'},
    {'id': 'P4', 'name': 'did you just take my food?',
     'source': {'title': 'Did you just bully my baby ?', 'views': 4153210},
     'hook': 'an instant confrontation in the first second, over something small',
     'beats': 'accusation, denial, evidence, a twist on who really did it'},
    {'id': 'P5', 'name': 'what happens when ___ meets ___',
     'source': {'title': 'What happens when you cross the street?', 'views': 1957583},
     'hook': 'a question title the viewer wants answered; the answer escalates',
     'beats': 'a simple action, an unexpected reaction, a bigger reaction, a silly ending'},
    {'id': 'P6', 'name': 'you want to ___ (the small want)',
     'source': {'title': 'You want to eat ice cream', 'views': 1549754},
     'hook': 'speaks to the viewer: a want everyone has, blocked by something silly',
     'beats': 'the want, obstacle, a bigger obstacle, a clever way round, a last small loss'},
    {'id': 'P7', 'name': 'building something in the snow',
     'source': {'title': 'Do you wanna build a snowman', 'views': 5434929},
     'hook': 'seasonal, cosy, a build that goes wrong',
     'beats': 'the plan, the build, it breaks, a fix that looks worse, proud anyway'},
]

# Original Leo and Mia ideas, used to seed the LLM writer when the hand-written stories are used up. Best first.
IDEAS = [
    {'id': 'i-remote', 'pattern': 'P1', 'place': 'a living room sofa', 'kind': 'a frantic search for the TV remote that is in a silly place; then a second lost thing turns up somewhere even sillier'},
    {'id': 'i-fries', 'pattern': 'P4', 'place': 'a pizza restaurant booth', 'kind': 'Leo accuses Mia of stealing his last slice; the evidence points at her; the real thief is a twist'},
    {'id': 'i-paint', 'pattern': 'P2', 'place': 'a hardware store', 'kind': 'choosing a paint color from a hundred nearly identical whites; the pick is the one already on the wall'},
    {'id': 'i-bee', 'pattern': 'P3', 'place': 'a picnic blanket', 'kind': 'Leo panics at a bee and Mia stays calm; then something tiny makes calm Mia panic and Leo becomes the hero'},
    {'id': 'i-icecream', 'pattern': 'P6', 'place': 'an ice cream truck line', 'kind': 'Leo wants the last ice cream and something silly keeps blocking him; he wins it and loses it in a funny way'},
    {'id': 'i-snowman', 'pattern': 'P7', 'place': 'a snowy street with lights', 'kind': 'a snowman contest where each fix makes Leo\'s snowman look worse; it still wins a surprising prize'},
    {'id': 'i-vacuum', 'pattern': 'P5', 'place': 'a living room sofa', 'kind': 'what happens when Leo tries a new robot vacuum: it chases him, then it obeys only Mia'},
    {'id': 'i-glasses', 'pattern': 'P1', 'place': 'a quiet library table', 'kind': 'Leo searches the whole library for his glasses while wearing them; Mia lets it go on far too long'},
    {'id': 'i-menu', 'pattern': 'P2', 'place': 'a cozy cafe counter', 'kind': 'a giant cafe menu Leo cannot choose from; Mia orders for him in one second and gets it exactly right'},
]


def _load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def viral_leads(radar=None):
    """True while Doodles' own views are too thin to steer (no storybook family has OWN_VIEWS_AFTER videos yet)."""
    radar = radar if radar is not None else _load(ROOT / 'data/doodles/demand-radar.json', {})
    fams = radar.get('families') or {}
    counts = [int((fams.get(f) or {}).get('videos') or 0) for f in STORYBOOK_FAMILIES]
    return not counts or min(counts) < OWN_VIEWS_AFTER


def trusted_families(radar=None):
    """Families whose own-view score may be used (OWN_VIEWS_AFTER videos or more)."""
    radar = radar if radar is not None else _load(ROOT / 'data/doodles/demand-radar.json', {})
    return [f for f, v in (radar.get('families') or {}).items() if f in STORYBOOK_FAMILIES and int(v.get('videos') or 0) >= OWN_VIEWS_AFTER]


# REMAKES: how many times a story may be built. Self-review rule (owner): below 10/10, fix and remake. v-keys build
# 20261220-2d88 (run 50726070750, 2026-12-21 00:10 AM CT) scored 7/10 on self-review: the fridge reveal, the keys in
# Mia's hand, the empty shelf and the milk in the pocket did not show (fridge off frame; Mia drawn in Leo's jacket).
# Acts rewritten 2026-12-21; v-keys is built once more.
# v-donut build 20261221-9ba6 (run 50776219677, 2026-12-21 4:03 AM CT) scored 6/10 on self-review (2026-12-21 7:05 AM CT):
# the box turned from pink to brown at a14, Leo held the box on "Mia's arms started to shake", Leo held a chocolate donut
# on "Plain. The same one as always." and ate the PINK sprinkle one while Mia ate the plain one. Causes fixed in the build
# station (prop colour lock in daily.py, picture check model and stricter question); v-donut is built once more.
REMAKES = {'v-keys': 2, 'v-donut': 2}


def next_story(hist_days):
    """The next hand-written viral-pattern story (viral_stories.STORIES) still to build, or None."""
    import importlib, sys
    from collections import Counter
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    vs = importlib.import_module('viral_stories')
    n = Counter(d.get('viral') or d.get('bank') for d in hist_days)
    return next((s for s in vs.STORIES if n[s['id']] < REMAKES.get(s['id'], 1)), None)


def next_idea(hist_days):
    """The next unused IDEA (for the LLM writer), or None."""
    used = {d.get('viral') for d in hist_days}
    return next((i for i in IDEAS if i['id'] not in used), None)


def pattern(pid):
    return next((p for p in PATTERNS if p['id'] == pid), None)


def source_of(story_id):
    """Pattern record for a viral story id (used in the build log and the history)."""
    return {'v-keys': 'P1', 'v-donut': 'P2', 'v-spider': 'P3'}.get(story_id)


if __name__ == '__main__':
    print('VIRAL BANK leads:', viral_leads(), '| trusted families:', trusted_families())
    for p in PATTERNS: print(' ', p['id'], p['name'], '|', p['source']['views'], 'views')
