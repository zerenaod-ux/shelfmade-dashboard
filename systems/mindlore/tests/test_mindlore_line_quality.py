import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'script'))
import line_quality as lq


def test_grammar_slips_are_caught():
    assert lq.problems("You think bad news hurts. Every little bad news adds up in 2010 studies.")
    assert lq.problems("It is a involuntary reset in 2011. Researchers found 40 percent.")
    assert lq.problems("It was a amazing result in 1998.")
    assert lq.problems("They found the the same thing in 2003.")


def test_filler_is_caught():
    p = lq.problems("You think you copy nobody. Wild, right? In 1999 Chartrand found people copied a stranger's foot shake.")
    assert any('filler' in x for x in p)
    # house-style beats are not filler (they are in most past stories)
    assert lq.problems("You think you choose alone. The result? In 1951 Asch showed 75 percent went along once. That's it.") == []
    assert lq.problems("Picture a news clip from 1990 that repeats all day. One piece of information clashes.") == []


def test_a_clean_story_passes():
    s = ("You think you would notice a gorilla. In 1999, Simons and Chabris asked people at Harvard to count basketball passes. "
         "Half of them never saw a person in a gorilla suit walk through. Your attention is a spotlight, and an hour of focus leaves a lot in the dark.")
    assert lq.problems(s, "You think you would notice a gorilla.") == []


def test_series_switch(monkeypatch):
    import importlib, os
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    monkeypatch.setenv('BRAND', 'mindlore'); monkeypatch.setenv('ML_SERIES', '1')
    import story_short; importlib.reload(story_short)
    assert story_short._ml_series_on()
    monkeypatch.setenv('ML_SERIES', '0'); assert not story_short._ml_series_on()
    monkeypatch.delenv('ML_SERIES'); assert not story_short._ml_series_on()   # rules.yml says off


def test_repeated_sentence():
    nar = 'Your quiet face triggers panic faster than shouting. That habit actually triggers panic faster than shouting. Babies cried.'
    assert any('repeats sentence' in p for p in lq.problems(nar))
