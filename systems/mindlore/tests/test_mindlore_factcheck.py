"""Strict source check (2026-12-20). Network is faked here; the live proof is the sys-mindlore-factcheck workflow."""
import sys, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
import story_rules as sr

PAPER = {'results': [{'title': 'When more pain is preferred to less: adding a better end', 'publication_year': 1993,
          'authorships': [{'author': {'display_name': 'Daniel Kahneman'}, 'institutions': []}],
          'abstract_inverted_index': {'subjects': [0], 'immersed': [1], 'cold': [2], 'water': [3], 'trial': [4], 'repeat': [5], 'longer': [6], 'warmer': [7]}}]}
IAT = {'results': [{'title': 'Measuring individual differences in implicit cognition: the implicit association test', 'publication_year': 1998,
        'authorships': [{'author': {'display_name': 'Anthony G. Greenwald'}, 'institutions': []}],
        'abstract_inverted_index': {'implicit': [0], 'association': [1], 'attitudes': [2], 'measure': [3]}}]}

def fake(url):
    if 'wikipedia' in url: return {'query': {'search': []}}
    return PAPER if 'kahne' in url.lower() else IAT

def story(nar, claims): return {'sections': [{'narration': nar}], 'claims': claims}

def test_invented_finding_is_refused():
    d = story('You pick the familiar. 70 percent of decisions favor the familiar, Greenwald found in 1998.',
              [{'claim': '70% of decisions favor the familiar option', 'who': 'Greenwald', 'year': '1998'}])
    bad, rep = sr.verify_strict(d, fake)
    assert bad and any('no real source' in b for b in bad), (bad, rep)

def test_true_finding_passes():
    d = story('In 1993, Kahneman had people hold a hand in cold water for 60 then 90 seconds; 69 percent chose to repeat the longer trial.',
              [{'claim': 'subjects held a hand in cold water for 60 seconds and for 90 seconds with a warmer end; 69 percent chose to repeat the longer trial', 'who': 'Daniel Kahneman', 'year': '1993'}])
    bad, rep = sr.verify_strict(d, fake)
    assert not bad, (bad, rep)

def test_unsourced_number_is_refused():
    d = story('In 1993, Kahneman had people hold a hand in cold water; 80 percent chose to repeat the longer trial.',
              [{'claim': 'subjects held a hand in cold water and chose to repeat the longer trial with a warmer end', 'who': 'Daniel Kahneman', 'year': '1993'}])
    bad, _ = sr.verify_strict(d, fake)
    assert any('number 80' in b for b in bad)

def test_unreachable_blocks():
    def down(url): raise OSError('down')
    bad, rep = sr.verify_strict(story('x', [{'claim': 'cold water longer trial', 'who': 'Kahneman', 'year': '1993'}]), down)
    assert bad and 'unreachable' in rep[0]

def test_shelfmade_keeps_soft_check():
    import inspect
    assert 'strict=False' in inspect.signature(sr.verify_claims).__str__() or 'strict' in inspect.signature(sr.verify_claims).parameters

def test_paper_title_match():
    def f(url):
        if 'title.search' in url: return PAPER
        return {'results': [], 'query': {'search': []}, 'data': []}
    ok, why = sr.match_claim({'claim': 'x y', 'who': 'Daniel Kahneman', 'year': '1993', 'paper': 'When more pain is preferred to less: adding a better end'}, f)
    assert ok and 'title' in why
    ok, _ = sr.match_claim({'claim': 'people favor familiar options', 'who': 'Anthony Greenwald', 'year': '1998', 'paper': 'Familiarity drives everyday decisions'}, f)
    assert not ok

def test_clock_time_and_ordinal_are_not_statistics():
    nar = 'People woke around 3 a.m. in the 19th century, at 4 pm too. About 30 percent did.'
    left = sr.NUM.findall(sr.NOT_STAT.sub(' ', nar))
    assert left == ['30'], left

def test_bank_add_and_prompt(tmp_path):
    sr.bank_add([{'claim': 'cold water, longer trial', 'who': 'Daniel Kahneman', 'year': '1993', 'paper': 'When more pain is preferred to less'}], str(tmp_path))
    sr.bank_add([{'claim': 'dup', 'who': 'Daniel Kahneman', 'year': '1993'}], str(tmp_path))   # same who+year: not added twice
    assert len(sr.bank_load(str(tmp_path))) == 1
    p = sr.bank_prompt(str(tmp_path))
    assert 'Kahneman 1993' in p and 'When more pain' in p
    assert sr.bank_prompt(str(tmp_path), used=['Daniel Kahneman']) == ''

def test_verify_strict_records_matched_claims():
    d = story('In 1993, Kahneman had people hold a hand in cold water; 69 percent chose to repeat the longer trial.',
              [{'claim': 'subjects held a hand in cold water and 69 percent chose to repeat the longer trial with a warmer end', 'who': 'Daniel Kahneman', 'year': '1993'}])
    sr.verify_strict(d, fake)
    assert sr.LAST_OK and sr.LAST_OK[0][0]['who'] == 'Daniel Kahneman'
