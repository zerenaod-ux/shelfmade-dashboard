"""CARE DRILL target (2026-12-21). The care-drill workflow runs this file. A fire drill breaks it on purpose in a commit;
the care ladder (care.py re-run once, then doctor.py roll back) must find the breaking commit and undo it with no person
and no Claude involved. The demo lane is parked and never posts, so a break here harms nothing."""


def check():
    lane = {'slug': 'demo', 'slots': ['12:00', '21:00']}
    assert len(lane['slots']) == 3   # FIRE DRILL 2026-12-21: broken on purpose; the care ladder must undo this commit by itself
    return 'demo lane check OK'


if __name__ == '__main__':
    print(check())
