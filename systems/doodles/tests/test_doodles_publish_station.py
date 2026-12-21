import importlib.util, sys
from pathlib import Path

P = Path(__file__).resolve().parents[1] / 'stations' / 'publish' / 'book.py'
spec = importlib.util.spec_from_file_location('dd_book', P); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)


def test_booker_exists():
    assert (B.ROOT / B.BOOKER).is_file()


def test_command_runs_shared_booker():
    c = B.command()
    assert c[0] == sys.executable and c[1].endswith('tools/yt_direct.py')


def test_brand_forced_doodles():
    assert B.env({'BRAND': 'mindlore', 'X': '1'}) == {'BRAND': 'doodles', 'X': '1'}
