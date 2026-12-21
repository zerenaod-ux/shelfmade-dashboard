"""PUBLISH STATION for Doodles (studio road plan Phase 1 step A, own lane step 3; 2026-12-20 10:30 PM CT).

The Doodles booking job (yt-doodles-shorts.yml) calls THIS station, never tools/yt_direct.py directly. Today the station
hands the run to the shared booker unchanged (same environment, same exit code) with BRAND forced to doodles, so a
mistaken BRAND can never book Doodles videos on another channel. When the lane moves to its own repo (step B) only
BOOKER below changes; the job does not change again.

  python book.py          book / verify / covers / retitle / park, as set by the job's environment
  python book.py where    print the booker path (for tests and the handbook)"""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]                 # repo root (systems/doodles/stations/publish/book.py)
# 2026-12-21: the shared booker runs the YouTube rules gate (systems/shared/youtube_rules.py) on every upload: settings
# and metadata are fixed first, content problems are held for a remake, posting never stops. Rules: studio-private YOUTUBE-RULES.md
BOOKER = 'tools/yt_direct.py'                              # path from ROOT; the only line that changes when the booker moves


def command():
    """The exact booker command. Pure, tested."""
    return [sys.executable, str(ROOT / BOOKER)]


def env(base=None):
    e = dict(os.environ if base is None else base)
    e['BRAND'] = 'doodles'
    return e


if __name__ == '__main__':
    if sys.argv[1:2] == ['where']:
        print(BOOKER); raise SystemExit(0)
    raise SystemExit(subprocess.call(command(), cwd=str(ROOT), env=env()))
