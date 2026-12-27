"""The second machine as a farm (2026-12-26): free runners draw the stills side by side. All offline: GitHub is a scripted
stand-in, the clock is a counter, the picture program writes a small picture, nothing outside tmp_path is written.
(No 'import pytest': sys-doodles-status loads this folder with unittest.)"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import cpu_stills as C
import cpu_farm as F
import test_cpu_stills as T      # the same stand-ins (Program, Clock, world, STORY, REMAKE)

ROOT = Path(__file__).resolve().parents[3]
SET = {'stills_cpu_scale': 0.5, 'stills_cpu_budget_min': 200, 'stills_cpu_remake_budget_min': 60, 'stills_cpu_picture_timeout_min': 50,
       'stills_cpu_upscale': 'lanczos', 'stills_cpu_shards': 6, 'stills_cpu_shard_budget_min': 150, 'stills_cpu_remake_shard_budget_min': 40}
BIG = {'prefix': T.PREFIX, 'jobs': [T.STORY['jobs'][0]] + [dict(T.STORY['jobs'][1], name='a%02d' % i) for i in range(1, 21)]}


# ---- who draws what

def test_roots_are_the_jobs_others_are_drawn_from():
    assert C.roots(T.STORY['jobs']) == ['master'] and C.roots(T.REMAKE['jobs']) == [] and C.roots([]) == []


def test_parts_cover_every_picture_once():
    names = lambda o: ['%s_%d' % (j['name'], s) for j, s in o]
    assert names(C.part_plan(BIG['jobs'], 'stills', 'roots')) == ['master_0']
    shares = [names(C.part_plan(BIG['jobs'], 'stills', '%d/6' % i)) for i in range(6)]
    assert [len(x) for x in shares] == [4, 4, 3, 3, 3, 3]
    assert sorted(sum(shares, []) + ['master_0']) == sorted(n[:-4] for n in C.wanted_names(BIG['jobs']))
    assert len(C.part_plan(BIG['jobs'], 'stills', None)) == 21


def test_remake_parts_give_six_different_lines_their_first_try():
    jobs = [{'name': 'f%d' % i, 'seeds': 3} for i in range(8)]
    first = [C.part_plan(jobs, 'remake', '%d/6' % i)[0] for i in range(6)]
    assert [(j['name'], s) for j, s in first] == [('f%d' % i, 0) for i in range(6)]
    assert C.part_plan(jobs, 'remake', 'roots') == []


def test_bad_part_stops():
    try: C.part_plan(BIG['jobs'], 'stills', '6/6'); assert False
    except SystemExit: pass


def test_wanted_names():
    assert C.wanted_names(T.REMAKE['jobs']) == ['a05_0.png', 'a05_1.png', 'a05_2.png', 'a05p_0.png', 'a05p_1.png', 'a05i_0.png', 'a05i_1.png']


# ---- the enlarger

def test_enlarge_same_size_is_left_alone():
    from PIL import Image
    im = Image.new('RGB', (1088, 1920))
    out, how = C.enlarge(im, 1088, 1920, 'esrgan', '/nowhere', _x2=lambda *a: 1 / 0)
    assert out is im and how == 'same size'


def test_enlarge_uses_the_enlarger_and_falls_back_to_lanczos():
    from PIL import Image
    im = Image.new('RGB', (544, 960), (9, 9, 9))
    out, how = C.enlarge(im, 1088, 1920, 'esrgan', '/nowhere', _x2=lambda i, h: Image.new('RGB', (1088, 1920), (1, 2, 3)))
    assert how == 'esrgan' and out.size == (1088, 1920) and out.getpixel((5, 5)) == (1, 2, 3)
    def broken(i, h): raise ImportError('no torch here')
    out, how = C.enlarge(im, 1088, 1920, 'esrgan', '/nowhere', _x2=broken)
    assert how == 'lanczos' and out.size == (1088, 1920) and out.getpixel((5, 5)) == (9, 9, 9)
    out, how = C.enlarge(im, 1088, 1920, 'esrgan', '/nowhere', _x2=lambda i, h: i)       # an enlarger that did not enlarge
    assert how == 'lanczos' and out.size == (1088, 1920)
    out, how = C.enlarge(im, 1088, 1920, 'lanczos', '/nowhere', _x2=lambda *a: 1 / 0)
    assert how == 'lanczos' and out.size == (1088, 1920)


def test_enlarger_result_of_another_size_is_fitted():
    from PIL import Image
    out, how = C.enlarge(Image.new('RGB', (528, 944)), 1088, 1920, 'esrgan', '/nowhere', _x2=lambda i, h: Image.new('RGB', (1056, 1888)))
    assert how == 'esrgan' and out.size == (1088, 1920)


# ---- one runner's share

def part(tmp_path, J, role, which, seconds=1600, settings=None, made=None):
    c = T.Clock(); p = T.Program(c, seconds)
    ok, detail = C.draw(J, tmp_path / 'out', role, _engine=lambda h: h / 'sd-cli', _models=lambda h: h / 'models', _run=p, _now=c.now,
                        _settings=settings or SET, part=which, on_made=(made.append if made is not None else None))
    return ok, detail, p, sorted(x.name for x in (tmp_path / 'out').glob('*.png'))


def test_roots_runner_draws_only_the_master_at_half_size(monkeypatch, tmp_path):
    T.world(monkeypatch, tmp_path); made = []
    ok, detail, p, pngs = part(tmp_path, BIG, 'stills', 'roots', made=made)
    from PIL import Image
    assert ok and pngs == ['master_0.png'] and len(p.cmds) == 1 and p.arg(0, '-W') == '544' and p.arg(0, '-H') == '960'
    assert Image.open(tmp_path / 'out' / 'master_0.png').size == (1088, 1920)
    assert [Path(x).name for x in made] == ['master_0.png']            # put on the release the moment it is made
    assert 'drawn at 50 percent size and enlarged (lanczos)' in detail and '26.7 min a picture' in detail


def test_a_shard_without_the_master_sets_nothing_up(monkeypatch, tmp_path):
    T.world(monkeypatch, tmp_path)
    def no_engine(home): raise AssertionError('must not be set up')
    c = T.Clock()
    ok, detail = C.draw(BIG, tmp_path / 'out', 'stills', _engine=no_engine, _models=no_engine, _run=None, _now=c.now, _settings=SET, part='2/6')
    assert not ok and detail == '0 of 3 pictures'


def test_an_empty_share_is_fine_and_sets_nothing_up(monkeypatch, tmp_path):
    T.world(monkeypatch, tmp_path)
    def no_engine(home): raise AssertionError('must not be set up')
    ok, detail = C.draw(T.REMAKE, tmp_path / 'out', 'remake', _engine=no_engine, _models=no_engine, _now=T.Clock().now, _settings=SET, part='roots')
    assert ok and detail == '0 of 0 pictures'


def test_a_shard_draws_its_share_from_the_master(monkeypatch, tmp_path):
    T.world(monkeypatch, tmp_path)
    part(tmp_path, BIG, 'stills', 'roots')
    ok, detail, p, pngs = part(tmp_path, BIG, 'stills', '0/6')
    assert ok and pngs == ['a01_0.png', 'a07_0.png', 'a13_0.png', 'a19_0.png', 'master_0.png'] and len(p.cmds) == 4 and '4 of 4 pictures' in detail


def test_a_stills_shard_stops_starting_pictures_at_its_budget(monkeypatch, tmp_path):
    T.world(monkeypatch, tmp_path)
    part(tmp_path, BIG, 'stills', 'roots')
    ok, detail, p, pngs = part(tmp_path, BIG, 'stills', '0/6', settings={**SET, 'stills_cpu_shard_budget_min': 60})
    assert not ok and len(p.cmds) == 2 and '2 of 4 pictures' in detail


def test_a_remake_shard_draws_one_picture(monkeypatch, tmp_path):
    T.world(monkeypatch, tmp_path)
    ok, detail, p, pngs = part(tmp_path, T.REMAKE, 'remake', '0/2')
    assert ok and len(p.cmds) == 1 and pngs == ['a05_0.png']          # a second 26 minute picture does not fit in 40


# ---- DONE.txt and the runner command

def test_done_text():
    t = C.done_text(T.STORY['jobs'], ['master_0.png', 'a01_0.png', 'part-roots.txt'], ['part roots: 1 of 1 pictures, 26.8 min a picture', ''])
    assert t.splitlines()[0] == 'DONE 2 of 3 pictures' and t.splitlines()[1] == 'missing: a02_0.png' and 'part roots' in t
    assert C.done_text(T.STORY['jobs'], C.wanted_names(T.STORY['jobs']), []).strip() == 'DONE 3 of 3 pictures'


class Gh:
    """Stand-in for the gh command inside a runner: a release is a folder."""
    def __init__(self, rel): self.rel = rel; self.calls = []
    def __call__(self, *a, timeout=600):
        self.calls.append(a)
        class R: returncode = 0; stdout = ''; stderr = ''
        if a[:2] == ('release', 'view'): R.stdout = '\n'.join(sorted(p.name for p in self.rel.iterdir()))
        elif a[:2] == ('release', 'upload'): (self.rel / Path(a[3]).name).write_bytes(Path(a[3]).read_bytes())
        elif a[:2] == ('release', 'download'):
            pat = re.compile('^' + re.escape(a[a.index('-p') + 1]).replace(r'\*', '.*') + '$'); d = Path(a[a.index('-D') + 1])
            for p in self.rel.iterdir():
                if pat.match(p.name): (d / p.name).write_bytes(p.read_bytes())
        return R


def test_farm_part_roots_then_shard_then_done(monkeypatch, tmp_path):
    cut = T.world(monkeypatch, tmp_path); (cut / 'sb' / 'x.json').write_text(json.dumps(T.STORY))
    rel = tmp_path / 'release'; rel.mkdir(); g = Gh(rel)
    def drawer(J, out, role, part=None, on_made=None):
        c = T.Clock()
        return C.draw(J, out, role, _engine=lambda h: h / 'sd-cli', _models=lambda h: h / 'models', _run=T.Program(c, 1600), _now=c.now, _settings=SET, part=part, on_made=on_made)
    assert C.farm_part('sb/x.json', tmp_path / 'r', 'stills', 'roots', 'doodles-cpustills-t', _gh=g, _draw=drawer) == 0
    assert sorted(p.name for p in rel.iterdir()) == ['master_0.png', 'part-roots.txt']
    assert C.farm_part('sb/x.json', tmp_path / 's0', 'stills', '0/2', 'doodles-cpustills-t', _gh=g, _draw=drawer) == 0
    assert C.farm_part('sb/x.json', tmp_path / 's1', 'stills', '1/2', 'doodles-cpustills-t', _gh=g, _draw=drawer) == 0
    assert C.farm_part('sb/x.json', tmp_path / 'd', 'stills', 'done', 'doodles-cpustills-t', _gh=g) == 0
    done = (rel / 'DONE.txt').read_text()
    assert done.splitlines()[0] == 'DONE 3 of 3 pictures' and 'part 0/2: 1 of 1 pictures' in done and 'part roots:' in done
    assert sorted(p.name for p in rel.glob('*.png')) == ['a01_0.png', 'a02_0.png', 'master_0.png']


def test_farm_part_shard_without_master_reports_and_fails(monkeypatch, tmp_path):
    cut = T.world(monkeypatch, tmp_path); (cut / 'sb' / 'x.json').write_text(json.dumps(T.STORY))
    rel = tmp_path / 'release'; rel.mkdir(); g = Gh(rel)
    assert C.farm_part('sb/x.json', tmp_path / 's0', 'stills', '0/2', 'doodles-cpustills-t', _gh=g) == 1
    assert 'NOT COMPLETE' in (rel / 'part-0-of-2.txt').read_text()


# ---- the build's side (cpu_farm.py)

def test_tag_is_one_per_step_of_one_build():
    assert F.tag_for('sb/20261226-ab12.json', 'stills', '52060000001') == 'doodles-cpustills-sb-20261226-ab12-stills-52060000001'
    assert F.tag_for('sb/fix/20261226-ab12/jobs.json', 'remake', 7) == 'doodles-cpustills-sb-fix-20261226-ab12-jobs-remake-7'
    assert not re.search(r'[^A-Za-z0-9_./-]', F.tag_for('sb/x y;z.json', 'stills', 'a b'))


def test_done_count_and_run_lookup():
    assert F.done_count('DONE 20 of 21 pictures\nmissing: a07_0.png\n') == (20, 21) and F.done_count('part 0/6: x') is None and F.done_count('') is None
    runs = {'workflow_runs': [{'id': 5, 'display_title': 'doodles-cpu-stills doodles-cpustills-other-1'}, {'id': 9, 'display_title': 'doodles-cpu-stills doodles-cpustills-t-1'}]}
    assert F.farm_run_id(runs, 'doodles-cpustills-t-1') == 9 and F.farm_run_id(runs, 'nope') is None and F.farm_run_id(None, 'x') is None


def test_detail_line_for_the_card():
    done = 'DONE 21 of 21 pictures\npart roots: 1 of 1 pictures, 27.0 min a picture, 34 min in all, drawn at 50 percent size and enlarged (esrgan)\npart 0/6: 4 of 4 pictures, 29.0 min a picture, 120 min in all, drawn at 50 percent size and enlarged (esrgan)\n'
    assert F.detail_line(21, 21, done, 158, 6, False) == '21 pictures, 28.0 min a picture, 158 min in all on 6 free runners, drawn at 50 percent size and enlarged (esrgan)'
    assert F.detail_line(9, 21, '', 200, 6, True) == '9 of 21 pictures, 200 min in all on 6 free runners, stopped at the time limit'


class Farm:
    """Scripted GitHub for the build's side: pictures appear on the release poll by poll; DONE.txt after `done_at` polls."""
    def __init__(self, names, done_at=3, done_text=None, start_rc=0, runs=None):
        self.names, self.done_at, self.done_text, self.start_rc, self.runs = names, done_at, done_text, start_rc, runs
        self.polls = 0; self.calls = []
    def now_names(self):
        n = self.names[:max(0, int(len(self.names) * min(1.0, self.polls / float(max(1, self.done_at)))))]
        return n + (['DONE.txt'] if self.done_at and self.polls >= self.done_at else [])
    def __call__(self, *a, timeout=300):
        self.calls.append(a)
        if a[0] == 'api' and len(a) > 3 and 'dispatches' in a[3]: return self.start_rc, '' if self.start_rc == 0 else 'HTTP 403: Resource not accessible'
        if a[0] == 'api' and '/releases/tags/' in a[1]: self.polls += 1; return 0, '\n'.join(self.now_names())
        if a[0] == 'api' and '/runs?per_page' in a[1]: return 0, json.dumps(self.runs or {'workflow_runs': []})
        if a[0] == 'api' and a[1] == '-X' and a[3].endswith('/cancel'): return 0, ''

        if a[:2] == ('release', 'download'):
            d = Path(a[a.index('-D') + 1])
            for n in self.now_names(): (d / n).write_bytes(b'png' if n.endswith('.png') else (self.done_text or 'DONE %d of %d pictures\n' % (len(self.names), len(self.names))).encode())
            return 0, ''
        raise AssertionError(a)
    def did(self, word): return [c for c in self.calls if any(word in str(x) for x in c)]


def farm(tmp_path, f, J=T.STORY, role='stills', monkeypatch=None):
    c = T.Clock(); c.sleep = lambda s: setattr(c, 't', c.t + s)
    ok, detail = F.draw(J, tmp_path / 'out', role, 'sb/x.json', _gh=f, _sleep=c.sleep, _now=c.now, _settings=SET)
    return ok, detail, c, sorted(p.name for p in (tmp_path / 'out').glob('*.png'))


def test_farm_draws_and_the_build_gets_every_picture(tmp_path, monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '77')
    f = Farm(C.wanted_names(T.STORY['jobs']))
    ok, detail, c, pngs = farm(tmp_path, f)
    assert ok and pngs == ['a01_0.png', 'a02_0.png', 'master_0.png'] and detail.startswith('3 pictures')
    start = f.did('dispatches')[0]
    assert 'inputs[jobs]=sb/x.json' in start and 'inputs[tag]=doodles-cpustills-sb-x-stills-77' in start and 'inputs[role]=stills' in start and 'ref=master' in start
    assert not f.did('/cancel')


def test_farm_that_cannot_be_started_is_a_reason(tmp_path):
    ok, detail, c, pngs = farm(tmp_path, Farm([], start_rc=1))
    assert not ok and 'could not be started' in detail and pngs == []


def test_farm_missing_a_picture_fails_the_stills_step(tmp_path):
    f = Farm(['master_0.png', 'a01_0.png'], done_text='DONE 2 of 3 pictures\nmissing: a02_0.png\n')
    ok, detail, c, pngs = farm(tmp_path, f)
    assert not ok and detail.startswith('2 of 3 pictures')


def test_farm_without_the_master_says_so(tmp_path):
    ok, detail, c, pngs = farm(tmp_path, Farm([], done_text='DONE 0 of 3 pictures\n'))
    assert not ok and detail.startswith('the master picture was not drawn')


def test_farm_over_its_time_is_cancelled_and_nothing_is_left_running(tmp_path, monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '77')
    f = Farm(['master_0.png'], done_at=0, runs={'workflow_runs': [{'id': 4242, 'display_title': 'doodles-cpu-stills doodles-cpustills-sb-x-stills-77'}]})
    f.now_names = lambda: ['master_0.png']
    ok, detail, c, pngs = farm(tmp_path, f)
    assert not ok and 'stopped at the time limit' in detail and 200 * 60 < c.t <= 202 * 60
    assert any(x[-1].endswith('/actions/runs/4242/cancel') for x in f.did('/cancel'))


def test_remake_takes_what_the_farm_has(tmp_path):
    f = Farm(['a05_0.png', 'a05p_0.png'], done_text='DONE 2 of 7 pictures\n')
    ok, detail, c, pngs = farm(tmp_path, f, J=T.REMAKE, role='remake')
    assert ok and pngs == ['a05_0.png', 'a05p_0.png'] and detail.startswith('2 of 7 pictures')
    assert 'inputs[role]=remake' in f.did('dispatches')[0]


def test_remake_with_nothing_is_a_failure_the_fix_step_tolerates(tmp_path):
    ok, detail, c, pngs = farm(tmp_path, Farm([], done_text='DONE 0 of 7 pictures\n'), J=T.REMAKE, role='remake')
    assert not ok and pngs == []


def test_gh_never_raises(monkeypatch):
    import subprocess
    def boom(*a, **k): raise OSError('no gh here')
    monkeypatch.setattr(subprocess, 'run', boom)
    rc, out = F.gh('api', 'x')
    assert rc == 99 and 'did not answer' in out and F.assets('t') == []


# ---- the wiring

def test_workflow_matrix_matches_the_rules_and_the_build_may_start_it():
    wf = (ROOT / '.github/workflows/doodles-cpu-stills.yml').read_text()
    n = int(C.settings()['stills_cpu_shards'])
    assert 'shard: [%s]' % ', '.join(str(i) for i in range(n)) in wf and '--part "${{ matrix.shard }}/%d"' % n in wf
    assert 'run-name: doodles-cpu-stills ${{ inputs.tag }}' in wf            # cancel() finds the run by this
    assert '--part roots' in wf and '--part done' in wf and wf.count('if: always()') == 2
    assert 'schedule' not in wf and 'secrets.' not in wf                      # started only by the build; needs no key
    b = (ROOT / '.github/workflows/doodles-storybook.yml').read_text()
    assert 'actions: write' in b.split('make:', 1)[1].split('steps:', 1)[0]


def test_chooser_sends_the_second_machine_to_the_farm(tmp_path, monkeypatch):
    import stills_machine as M
    cut = tmp_path / 'cutout'; (cut / 'sb').mkdir(parents=True)
    (cut / 'sb' / 'x.json').write_text(json.dumps(T.STORY))
    monkeypatch.setattr(M, 'CUTOUT', cut); monkeypatch.setenv('DOODLES_MACHINE_FILE', str(tmp_path / 'work' / 'M.txt'))
    monkeypatch.setenv('DOODLES_STILLS_MACHINE', 'cpu'); monkeypatch.delenv('DOODLES_STILLS_ROLE', raising=False)
    monkeypatch.setattr(M, 'rules', lambda: {'stills_kaggle_wait_min': 30, 'stills_second_machine': 'farm', 'stills_kaggle_reserve_hours': 1.0,
                                              'stills_second_machine_review': 'owner', 'stills_kaggle_remake_budget_min': 30})
    seen = []
    monkeypatch.setattr(F, 'draw', lambda J, out, role, jobs_path: (seen.append((role, jobs_path)), (True, '3 pictures'))[1])
    def no_kaggle(*a, **k): raise AssertionError('forced second machine must not ask Kaggle')
    assert M.main(['sb/x.json', str(tmp_path / 'o'), 'x/y', '90'], _kaggle_draw=no_kaggle) == 0
    assert seen == [('stills', 'sb/x.json')]
    assert (tmp_path / 'work' / 'M.txt').read_text() == 'stills: second machine (runner CPU) (3 pictures)\n'
