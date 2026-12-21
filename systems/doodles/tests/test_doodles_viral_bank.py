"""Viral pattern bank (Ideas station, 2026-12-20): switch rule, next story, story shape."""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from systems.doodles.stations.ideas import viral_bank as vb, viral_stories as vs


def test_switch_rule():
    thin = {'families': {f: {'videos': 3} for f in vb.STORYBOOK_FAMILIES}}
    assert vb.viral_leads(thin)
    full = {'families': {f: {'videos': 30} for f in vb.STORYBOOK_FAMILIES}}
    assert not vb.viral_leads(full)
    half = {'families': {**{f: {'videos': 40} for f in vb.STORYBOOK_FAMILIES}, 'home': {'videos': 5}}}
    assert vb.viral_leads(half) and 'home' not in vb.trusted_families(half) and 'food' in vb.trusted_families(half)
    assert vb.viral_leads({})


def test_next_story_skips_used():
    assert vb.next_story([])['id'] == 'v-keys'
    once = [{'bank': 'v-keys', 'viral': 'v-keys'}]
    assert vb.next_story(once)['id'] == ('v-keys' if vb.REMAKES.get('v-keys', 1) > 1 else 'v-donut')
    assert vb.next_story(once * vb.REMAKES.get('v-keys', 1))['id'] == 'v-donut'
    done = [{'viral': s['id']} for s in vs.STORIES for _ in range(vb.REMAKES.get(s['id'], 1))]
    assert vb.next_story(done) is None
    assert vb.next_idea([])['id'] == vb.IDEAS[0]['id']


def test_story_shape():
    for s in vs.STORIES:
        assert s['shots'][0]['act'] is None and all(x['act'] for x in s['shots'][1:])
        assert all(len(x['say'].split()) <= 12 for x in s['shots'])
        assert 110 <= sum(len(x['say'].split()) for x in s['shots']) <= 155
        title = vs.HOOKS[s['id']][1]
        assert 4 <= len(re.findall(r"[A-Za-z0-9']+", title.split('|')[0])) <= 8
        assert vb.pattern(vb.source_of(s['id']))
