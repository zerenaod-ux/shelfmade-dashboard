"""2026-12-13: a comment typed inside parentheses broke kaggle_make.py and a whole Doodles run failed. Every engine file must compile."""
import py_compile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_every_engine_file_compiles(tmp_path):
    for f in sorted((ROOT / 'doodles_engine').glob('*.py')) + sorted((ROOT / 'motion_modal').glob('*.py')):
        py_compile.compile(str(f), cfile=str(tmp_path / (f.stem + '.pyc')), doraise=True)
