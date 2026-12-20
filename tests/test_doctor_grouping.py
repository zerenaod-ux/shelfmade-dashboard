"""2026-12-20: one doctor card per workflow; a repeat adds a comment and the count goes in the title."""
import doctor


def run(existing, count):
    calls = []
    doctor.sh = lambda *a, **k: (calls.append(a), existing if a[:3] == ('gh', 'issue', 'list') else '')[1]
    doctor.issue('Doctor: x', 'body', count=count)
    return [c for c in calls if c[:2] == ('gh', 'issue')]


def test_first_failure_makes_one_card():
    c = run('', 1)
    assert c[-1][:3] == ('gh', 'issue', 'create') and 'Doctor: x' in c[-1] and not any('failed' in str(x) for x in c[-1])


def test_repeat_comments_and_counts_in_title():
    c = run('12', 3)
    assert ('gh', 'issue', 'comment', '12', '--body', 'body') in c
    assert ('gh', 'issue', 'edit', '12', '--title', 'Doctor: x (failed 3 times)') in c
    assert not any(x[2] == 'create' for x in c)
