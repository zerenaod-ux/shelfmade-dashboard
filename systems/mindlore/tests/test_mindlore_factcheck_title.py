"""2026-12-20: the paper-title path must not accept a same-surname paper on another subject (Cartwright 1991 case)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import story_rules as s


def _fake(title, author):
    return lambda url: {'results': [{'title': title, 'publication_year': 1991, 'authorships': [{'author': {'display_name': author}}]}]} if 'title.search' in url else {}


def test_other_subject_same_surname_is_refused():
    c = {'who': 'Rosalind Cartwright', 'year': '1991', 'claim': 'Depressed patients who had bad dreams during REM sleep recovered',
         'paper': 'Balance of care for the dying between hospitals and the community'}
    assert not s.match_claim(c, fetch=_fake(c['paper'], 'A Cartwright'))[0]


def test_matching_subject_passes():
    c = {'who': 'Rosalind Cartwright', 'year': '1991', 'claim': 'bad dreams helped divorce recovery', 'paper': 'Dreams and adaptation to divorce'}
    assert s.match_claim(c, fetch=_fake(c['paper'], 'Rosalind Cartwright'))[0]
