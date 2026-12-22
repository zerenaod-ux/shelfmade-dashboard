"""Every apt call in a workflow has a time limit (2026-12-22, 3:15 AM CT).

Why: on Dec 22 a runner's apt install stalled twice. HT render part 7 failed after three stalled tries (run 50961154453,
03:28 UTC), and ht-yt run 51013192036 sat 24 minutes in an apt step with no limit and held every How It Ticks booking
queued behind it. A step with no limit can hold a posting job until the job's own limit (40 minutes or more).

The rule this test keeps: every `apt-get update` and `apt-get install` in .github/workflows is written
`timeout <seconds> sudo apt-get ...`. The shared pattern for a new install step is:

  ( for t in 1 2 3; do timeout 120 sudo apt-get update -qq || true; timeout 240 sudo apt-get install -y -qq PKGS && exit 0;
    echo "apt try $t failed or stalled"; sleep 10; done; echo "APT INSTALL FAILED"; exit 1 )

It ends 0 or 1 like the plain install did, so a build that needs the tool still fails and a posting step marked
continue-on-error still goes on. tools/care.py reads the words APT INSTALL FAILED: it re-runs once and opens no card.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CALL = re.compile(r'apt-get\b[^;&|\n]*?\b(update|install)\b')
GUARDED = re.compile(r'timeout \d+s? sudo apt-get\b[^;&|\n]*?\b(update|install)\b')


def unguarded(text):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith('#'):
            continue
        if len(CALL.findall(line)) != len(GUARDED.findall(line)):
            out.append((n, line.strip()[:120]))
    return out


def test_every_apt_call_has_a_time_limit():
    bad = []
    for p in sorted((ROOT / '.github' / 'workflows').glob('*.y*ml')):
        bad += ['%s:%d %s' % (p.name, n, l) for n, l in unguarded(p.read_text())]
    assert not bad, 'apt without a time limit (use the pattern in this file):\n' + '\n'.join(bad)


def test_the_check_itself():
    assert unguarded('run: sudo apt-get update -qq && sudo apt-get install -y ffmpeg')
    assert unguarded('run: timeout 120 sudo apt-get update -qq; sudo apt-get install -y ffmpeg')
    assert unguarded('run: sudo apt-get -qq install -y ffmpeg')
    assert not unguarded('run: timeout 120 sudo apt-get update -qq || true; timeout 240 sudo apt-get install -y -qq ffmpeg')
    assert not unguarded('run: timeout 180s sudo apt-get install -y -qq ffmpeg > /dev/null')
    assert not unguarded('  # apt-get install hung twice today')
    assert not unguarded('run: sudo rm -f /var/lib/man-db/auto-update')
