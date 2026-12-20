"""2026-12-20: placed sound events (click, snap, tap, zip) and quiet part groups in tools/ht3d_parts_foley.py."""
import importlib.util, pathlib
import numpy as np

spec = importlib.util.spec_from_file_location('pf', pathlib.Path(__file__).resolve().parents[1] / 'tools' / 'ht3d_parts_foley.py')
pf = importlib.util.module_from_spec(spec); spec.loader.exec_module(pf)


def motion(events=(), quiet=()):
    still = [[0, 0, 0, 0, 0, 0]] * 48
    moving = [[i * .5, 0, 0, 0, 0, 0] for i in range(48)]
    return {'fps': 24, 'seconds': 2, 'parts': {'hook': moving, 'post': still}, 'events': list(events), 'quiet': list(quiet)}


def test_events_are_placed_at_their_time():
    n = 2 * pf.SR
    out, rep = pf.render(motion([{'t': 1.0, 'kind': 'snap', 'level': 1, 'dur': 0}], ['hook']), n)
    assert 'events=1' in rep and 'hook=quiet' in rep
    assert np.abs(out[:int(.95 * pf.SR)]).max() < 1e-6          # nothing before the snap
    assert np.abs(out[pf.SR:pf.SR + 2000]).max() > .3            # the snap is there


def test_without_quiet_the_hook_makes_its_own_sound():
    out, rep = pf.render(motion(), 2 * pf.SR)
    assert any(r.startswith('hook=') and 'quiet' not in r for r in rep)
