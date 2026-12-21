import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'check'))
import fallback_revoice as fr

BODY = ('## Review this video\n\n**Video:** https://res.cloudinary.com/x/old.mp4\n\n**Automatic checks:**\n```\nOK  length\n'
        'NO  Bella fallback, needs a re-voice in Andrew (the Microsoft voice failed during the build). It will not be booked in Bella.\n```\n'
        '<!--DATA %s DATA-->' % json.dumps({'tag': 'shorts-wb-1-short1', 'brand': 'shelfmade', 'url': 'https://res.cloudinary.com/x/old.mp4', 'title': 'T'}))


def test_finds_marked_shelfmade_card_only():
    assert fr.is_fallback(BODY)
    assert not fr.is_fallback(BODY.replace('Bella fallback', 'Something else'))
    assert not fr.is_fallback(BODY.replace('"shelfmade"', '"mindlore"'))


def test_fix_body_points_at_new_video_and_drops_the_mark():
    b = fr.fix_body(BODY, 'https://res.cloudinary.com/x/new.mp4')
    assert 'Bella fallback' not in b and 'old.mp4' not in b
    assert b.count('new.mp4') == 2 and 'OK  length' in b
    d = fr.data_of(b)
    assert d['url'].endswith('new.mp4') and d['tag'] == 'shorts-wb-1-short1' and 'revoiced' in d
