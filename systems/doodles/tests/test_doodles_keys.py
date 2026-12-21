"""Own lane step 4 (2026-12-20): the Doodles lane's jobs use only the secrets listed in systems/doodles/keys.json."""
import json, re
from pathlib import Path
R = Path(__file__).resolve().parents[3]
K = json.loads((R / 'systems/doodles/keys.json').read_text())


def test_lane_jobs_use_only_doodles_keys():
    allowed = set(K['doodles_own']) | set(K['shared_accounts'])
    for job in K['lane_jobs']:
        used = set(re.findall(r'secrets\.([A-Z0-9_]+)', (R / '.github/workflows' / job).read_text()))
        assert used <= allowed, '%s uses keys outside the Doodles lane: %s' % (job, sorted(used - allowed))


def test_no_other_channel_key_in_lane():
    for job in K['lane_jobs']:
        t = (R / '.github/workflows' / job).read_text()
        for other in ('SHELFMADE', 'MINDLORE', 'HOWITTICKS', 'GEARY'):
            assert ('_' + other) not in t, '%s names a %s key' % (job, other)
