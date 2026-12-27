"""How It Ticks: a refused film never costs the day (2026-12-26). tools/ht3d_daily.py --after-refusal: the pure parts, and
main() with GitHub stood in for (nothing leaves this machine, and no real file is written)."""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import ht3d_daily as D


def test_the_next_queue_film_replaces_the_refused_one():
    assert D.after_refusal('scissors', [], ['scissors', 'roller_blind', 'mech_pencil', 'zipper'], 3) == ['roller_blind', 'mech_pencil', 'zipper']
    assert D.after_refusal('scissors', [], ['roller_blind', 'mech_pencil', 'zipper'], 1) == ['roller_blind']
    assert D.after_refusal('scissors', [], ['scissors'], 3) == []
    assert D.after_refusal('scissors', [], ['roller_blind'], 0) == []                 # the day's 3 films are made: nothing more


def test_the_runs_own_chain_goes_first_is_never_cut_and_is_topped_up_from_the_queue():
    assert D.after_refusal('a', ['b', 'c'], ['d', 'b', 'e'], 3) == ['b', 'c', 'd']
    assert D.after_refusal('a', ['b', 'c'], ['d'], 0) == ['b', 'c']                    # a chain a person started is kept whole
    assert D.after_refusal('a', ['a', 'b', 'b', ''], ['a', 'c'], 2) == ['b', 'c']      # never the refused film, never a film twice


def test_refusal_record_is_newest_first_one_per_run_and_bounded():
    old = {'films': [{'topic': 'x', 'run': '1'}, {'topic': 'scissors', 'run': '7', 'reason': 'old'}]}
    r = D.refusal_record(old, 'scissors', 7, 'look', 'RULE BROKEN colour: saturation 5 is under 12', 'roller_blind', '2026-12-27T04:00:00Z')
    assert [f['run'] for f in r['films']] == ['7', '1']
    f = r['films'][0]
    assert f['topic'] == 'scissors' and f['stage'] == 'look' and f['started_instead'] == 'roller_blind' and f['at'] == '2026-12-27T04:00:00Z'
    assert f['frames'] == 'release ht3d-cpucheck-scissors-lookrefused-7' and 'saturation 5' in f['reason']
    v = D.refusal_record({}, 'mech_pencil', 9, 'voice', '', '', 't')['films'][0]
    assert v['frames'] == '' and v['reason'].startswith('no reason was passed on')
    many = {'films': [{'topic': 't', 'run': str(i)} for i in range(200)]}
    assert len(D.refusal_record(many, 'z', 'new', 'look', 'r', '', 't')['films']) == D.KEEP_REFUSED


class GitHub:
    """Stands in for the gh command: runs, the queue, releases; remembers what was started."""
    def __init__(self, mp, tmp, runs, films, rels=()):
        self.posts = []; self.jobs = {}
        def gh(*a):
            url = next((x for x in a if x.startswith('repos/')), '')
            if '-X' in a: self.posts.append([x for x in a if x.startswith('inputs[')]); return ''
            if 'ht3d-cpu-queue.json' in url: return json.dumps({'films': films})
            if '/releases' in url: return json.dumps(list(rels))
            if '/jobs' in url: return json.dumps({'jobs': self.jobs.get(url.split('/runs/')[1].split('/')[0], [])})
            if '/runs' in url: return json.dumps({'workflow_runs': runs})
            raise AssertionError(url)
        mp.setattr(D, 'gh', gh); mp.setattr(D, 'REFUSED', tmp / 'refused.json'); mp.delenv('HT3D_SAME_HOUR', raising=False)
        root = tmp / 'root'; (root / 'scripts' / 'ht3d').mkdir(parents=True); (root / 'motion_modal' / 'scenes').mkdir(parents=True)
        for f in films:
            (root / 'scripts' / 'ht3d' / (f['topic'] + '.json')).write_text('{}'); (root / 'motion_modal' / 'scenes' / (f['topic'] + '.py')).write_text('')
        mp.setattr(D, 'ROOT', root)
        import ht3d_variety as V
        mp.setattr(V, 'problems', lambda *a, **k: []); mp.setattr(V, 'load_ledger', lambda: []); mp.setattr(V, 'load_script', lambda t: {}); mp.setattr(V, 'facts', lambda t, s: {'topic': t})
        self.tmp = tmp

    def refused(self):
        return json.loads((self.tmp / 'refused.json').read_text())['films']


ME = {'id': 500, 'status': 'in_progress', 'display_title': 'ht3d-film-cpu scissors', 'created_at': '2099-01-01T00:00:00Z', 'conclusion': None}
QUEUE = [{'topic': 'done_film', 'delivered': True}, {'topic': 'scissors'}, {'topic': 'roller_blind'}, {'topic': 'mech_pencil'}]


def test_a_refused_film_starts_the_next_one_at_once_and_is_recorded(monkeypatch, tmp_path):
    g = GitHub(monkeypatch, tmp_path, [ME], QUEUE)
    assert D.main(refused='scissors', own_run='500', reason='RULE BROKEN colour', stage='look') == 0
    assert len(g.posts) == 1 and 'inputs[topic]=roller_blind' in g.posts[0] and 'inputs[next]=mech_pencil' in g.posts[0]
    f = g.refused()[0]
    assert (f['topic'], f['run'], f['stage'], f['started_instead']) == ('scissors', '500', 'look', 'roller_blind')


def test_only_one_chain_at_a_time(monkeypatch, tmp_path):
    other = {'id': 501, 'status': 'in_progress', 'display_title': 'ht3d-film-cpu doorbell', 'created_at': '2099-01-01T00:00:00Z', 'conclusion': None}
    g = GitHub(monkeypatch, tmp_path, [ME, other], QUEUE)
    assert D.main(refused='scissors', own_run='500', reason='r', stage='look') == 0
    assert g.posts == [] and 'already rendering' in g.refused()[0]['started_instead']


def test_the_days_limit_still_holds(monkeypatch, tmp_path):
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    rels = [{'tag_name': 'ht3d-%s-1' % t, 'created_at': now, 'name': 'How It Ticks 3D (CPU) - x'} for t in ('f1', 'f2', 'f3')]
    g = GitHub(monkeypatch, tmp_path, [ME], QUEUE + [{'topic': 'f1'}, {'topic': 'f2'}, {'topic': 'f3'}], rels)
    assert D.main(refused='scissors', own_run='500', reason='r', stage='look') == 0
    assert g.posts == [] and 'limit 3 a day' in g.refused()[0]['started_instead']


def test_the_parked_switch_records_and_starts_nothing(monkeypatch, tmp_path):
    g = GitHub(monkeypatch, tmp_path, [ME], QUEUE); monkeypatch.setenv('HT3D_SAME_HOUR', 'off')
    assert D.main(refused='scissors', own_run='500', reason='r', stage='look') == 0
    assert g.posts == [] and g.refused()[0]['topic'] == 'scissors'


def test_a_dry_run_writes_and_starts_nothing(monkeypatch, tmp_path):
    g = GitHub(monkeypatch, tmp_path, [ME], QUEUE)
    assert D.main(dry=True, refused='scissors', own_run='500', reason='r', stage='look') == 0
    assert g.posts == [] and not (tmp_path / 'refused.json').exists()


def test_the_twice_daily_run_is_unchanged_it_waits_while_a_film_renders(monkeypatch, tmp_path):
    g = GitHub(monkeypatch, tmp_path, [ME], QUEUE)
    assert D.main() == 0 and g.posts == [] and not (tmp_path / 'refused.json').exists()
    g2 = GitHub(monkeypatch, tmp_path / 'b', [dict(ME, status='completed', conclusion='success', display_title='ht3d-film-cpu other')], QUEUE)
    assert D.main() == 0 and 'inputs[topic]=scissors' in g2.posts[0] and 'inputs[next]=roller_blind,mech_pencil' in g2.posts[0]


def test_a_look_check_in_progress_does_not_hold_the_queue(monkeypatch, tmp_path):
    check = {'id': 502, 'status': 'in_progress', 'display_title': 'ht3d-film-cpu scissors (look check)', 'created_at': '2099-01-01T00:00:00Z', 'conclusion': None}
    g = GitHub(monkeypatch, tmp_path, [check], QUEUE)
    assert D.main() == 0 and 'inputs[topic]=scissors' in g.posts[0]


def step(name, c='failure'): return {'name': name, 'conclusion': c}


def test_variety_only_reads_the_failed_steps():
    v = [{'name': 'voice', 'steps': [step('Run actions/checkout@v4', 'success'), step(D.VARIETY_STEP)]}, {'name': 'look', 'steps': []}]
    assert D.variety_only(v) is True
    assert D.variety_only([{'name': 'look', 'steps': [step('Self-repair of a refused look (colour, brightness)')]}]) is False
    assert D.variety_only(v + [{'name': 'render (3)', 'steps': [step('Render this job\'s frames on CPU')]}]) is False
    assert D.variety_only([{'name': 'voice', 'steps': [step('x', 'success')]}]) is False      # nothing failed that we can name: keep passing it over
    wf = (pathlib.Path(__file__).resolve().parents[1] / '.github' / 'workflows' / 'ht3d-film-cpu.yml').read_text()
    assert '- name: ' + D.VARIETY_STEP + '\n' in wf


def test_a_film_stopped_only_by_the_variety_gate_is_tried_again_and_a_refused_look_is_not(monkeypatch, tmp_path):
    done = lambda i, t: {'id': i, 'status': 'completed', 'conclusion': 'failure', 'display_title': 'ht3d-film-cpu ' + t, 'created_at': '2099-01-01T00:00:0%dZ' % i}
    g = GitHub(monkeypatch, tmp_path, [done(1, 'scissors'), done(2, 'roller_blind')], QUEUE)
    g.jobs = {'1': [{'name': 'look', 'steps': [step('Self-repair of a refused look (colour, brightness)')]}], '2': [{'name': 'voice', 'steps': [step(D.VARIETY_STEP)]}]}
    assert D.main() == 0
    assert 'inputs[topic]=roller_blind' in g.posts[0] and 'inputs[next]=mech_pencil' in g.posts[0]      # scissors stays passed over
