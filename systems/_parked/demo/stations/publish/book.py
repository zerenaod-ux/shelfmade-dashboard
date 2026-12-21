"""PUBLISH STATION for Demo Lane (made by tools/channel_factory.py on 2026-12-20 11:31 PM CT from the Doodles publish station).

The lane's booking job calls THIS station, never tools/yt_direct.py directly. It hands the run to the shared booker
(variety guard, upload cap and repeat guard live there) with BRAND forced to "demo", so a mistaken BRAND can never
book this lane's videos on another channel. The booker knows the brand only after `channel_factory.py activate`
(it prints the BRANDS entry to add); until then a booking run stops with "unknown BRAND".

  python book.py          book / verify / covers / retitle / park, as set by the job's environment
  python book.py where    print the booker path (for tests and the handbook)"""
import os, subprocess, sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools').is_dir())   # repo root, live or parked
BOOKER = 'tools/yt_direct.py'                              # path from ROOT; the only line that changes when the booker moves
BRAND = 'demo'


def command():
    """The exact booker command. Pure, tested."""
    return [sys.executable, str(ROOT / BOOKER)]


def env(base=None):
    e = dict(os.environ if base is None else base)
    e['BRAND'] = BRAND
    return e


if __name__ == '__main__':
    if sys.argv[1:2] == ['where']:
        print(BOOKER); raise SystemExit(0)
    raise SystemExit(subprocess.call(command(), cwd=str(ROOT), env=env()))
