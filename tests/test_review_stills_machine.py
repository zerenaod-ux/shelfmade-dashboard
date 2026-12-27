"""Review card (2026-12-26): a Doodles pack says which machine drew its pictures; a video with pictures from the second
machine carries SECOND_MACHINE_REVIEW.txt and must never be auto-approved (checks-warn waits for the owner)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review_publish as RP


def test_kaggle_pack_gets_an_info_line_and_no_hold(tmp_path):
    (tmp_path / 'STILLS_MACHINE.txt').write_text('stills: kaggle; remake: kaggle\n')
    hold, lines = RP.stills_machine_lines(tmp_path)
    assert hold is False and lines == ['INFO pictures drawn by: stills: kaggle; remake: kaggle']


def test_second_machine_pack_is_held_for_the_owner(tmp_path):
    (tmp_path / 'STILLS_MACHINE.txt').write_text('stills: second machine (runner CPU) (22 pictures)\n')
    (tmp_path / 'SECOND_MACHINE_REVIEW.txt').write_text('pictures drawn by the second machine\n')
    hold, lines = RP.stills_machine_lines(tmp_path)
    assert hold is True and lines[0].startswith('INFO pictures drawn by: stills: second machine')
    assert lines[1].startswith('NO  pictures drawn by the second machine') and 'look at the pictures before approving' in lines[1]


def test_other_channels_and_older_packs_are_untouched(tmp_path):
    assert RP.stills_machine_lines(tmp_path) == (False, [])


def test_the_card_code_uses_it_and_a_hold_can_only_lower_the_checks():
    src = Path(RP.__file__).read_text()
    assert '_hold, _ml = stills_machine_lines(d)' in src and 'if _hold: okq = False' in src
