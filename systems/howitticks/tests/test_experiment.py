import datetime, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import experiment as ex


def test_groups_and_verdict(tmp_path):
    (tmp_path / 'a.json').write_text(json.dumps({'opening_lab': {'new_first_line': 'Why?'}}))
    (tmp_path / 'b.json').write_text(json.dumps({}))
    q = {'films': [{'topic': 'a', 'tag': 'ta'}, {'topic': 'b', 'tag': 'tb'}]}
    done = {'ta': {'video': 'VA'}, 'tb': {'video': 'VB'}}
    vh = {'VA': {'published': '2026-12-01T00:00:00Z', 'snaps': [['2026-12-02T00:00+00:00', 10], ['2026-12-04T06:00+00:00', 50], ['2026-12-08T06:00+00:00', 90]]},
          'VB': {'published': '2026-12-01T00:00:00Z', 'snaps': [['2026-12-04T00:00+00:00', 20]]}}
    r = ex.report(q, tmp_path, vh, done, now=datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc))
    by = {x['topic']: x for x in r['rows']}
    assert by['a']['group'] == 'new_first_line' and by['a']['views_3d'] == 50 and by['a']['views_7d'] == 90
    assert by['b']['group'] == 'plain' and by['b']['views_3d'] == 20
    assert r['verdict'].startswith('not enough films')
