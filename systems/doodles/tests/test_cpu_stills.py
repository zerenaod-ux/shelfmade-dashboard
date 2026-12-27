"""The second machine (2026-12-26): the runner's CPU draws the stills with the same model, prompts, seeds and reference
rules as the Kaggle kernel. All offline: the picture program is a stand-in that writes a small picture, the clock is a
counter, and nothing outside tmp_path is written. (No 'import pytest': sys-doodles-status loads this folder with unittest.)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import cpu_stills as C

PREFIX = {'scene': 'SCENE: ', 'variant': 'CHANGE ONLY: ', 'insert': 'CLOSE-UP: '}
STORY = {'prefix': PREFIX, 'jobs': [
    {'name': 'master', 'kind': 'scene', 'prompt': 'a market', 'w': 1088, 'h': 1920, 'seed': 488, 'seeds': 1},
    {'name': 'a01', 'kind': 'variant', 'prompt': 'Leo points', 'src_out': 'master_0', 'w': 1088, 'h': 1920, 'seed': 32, 'seeds': 1},
    {'name': 'a02', 'kind': 'variant', 'prompt': 'Mia laughs', 'src_out': 'master_0', 'w': 1088, 'h': 1920, 'seed': 33, 'seeds': 1}]}
REMAKE = {'prefix': PREFIX, 'jobs': [
    {'name': 'a05', 'kind': 'variant', 'prompt': 'x', 'src': 'sb/fix/s1/master_0.png', 'w': 1088, 'h': 1920, 'seed': 531, 'seeds': 3},
    {'name': 'a05p', 'kind': 'variant', 'prompt': 'x', 'src': 'https://example.invalid/rel/a04_0.png', 'w': 1088, 'h': 1920, 'seed': 781, 'seeds': 2},
    {'name': 'a05i', 'kind': 'insert', 'prompt': 'a jar', 'src': 'sb/fix/s1/master_0.png', 'w': 1088, 'h': 1920, 'seed': 931, 'seeds': 2}]}
SET = {'stills_cpu_scale': 1.0, 'stills_cpu_budget_min': 200, 'stills_cpu_remake_budget_min': 60, 'stills_cpu_picture_timeout_min': 40}


class Clock:
    def __init__(self): self.t = 0.0
    def now(self): return self.t


class Program:
    """Stand-in for stable-diffusion.cpp: writes a picture of the asked size and takes `seconds` on the counted clock."""
    def __init__(self, clock, seconds=300, fail=()):
        self.clock, self.seconds, self.fail, self.cmds = clock, seconds, set(fail), []
    def __call__(self, cmd, timeout):
        from PIL import Image
        self.cmds.append(cmd); self.clock.t += self.seconds
        class R: returncode = 0; stdout = ''; stderr = ''
        if len(self.cmds) in self.fail: R.returncode = 1; R.stderr = 'out of memory'; return R
        w, h = int(cmd[cmd.index('-W') + 1]), int(cmd[cmd.index('-H') + 1])
        Image.new('RGB', (w, h), (200, 120, 40)).save(cmd[cmd.index('-o') + 1])
        return R
    def arg(self, i, flag): return self.cmds[i][self.cmds[i].index(flag) + 1]


def world(monkeypatch, tmp_path):
    """A stand-in cutout folder with a reference frame and a remake master, and a private home for the machine."""
    from PIL import Image
    cut = tmp_path / 'cutout'; (cut / 'assets').mkdir(parents=True); (cut / 'sb' / 'fix' / 's1').mkdir(parents=True)
    Image.new('RGB', (1080, 1920), (10, 20, 30)).save(cut / 'assets' / 'ref_base.png')
    Image.new('RGB', (1088, 1920), (30, 20, 10)).save(cut / 'sb' / 'fix' / 's1' / 'master_0.png')
    monkeypatch.setattr(C, 'CUTOUT', cut)
    monkeypatch.setenv('DOODLES_CPU_HOME', str(tmp_path / 'home'))
    monkeypatch.setattr(C, 'fetch', lambda url, home: str(cut / 'sb' / 'fix' / 's1' / 'master_0.png'))   # never the network
    return cut


def go(tmp_path, J, role='stills', seconds=300, fail=(), settings=None, engine=None):
    c = Clock(); p = Program(c, seconds, fail)
    ok, detail = C.draw(J, tmp_path / 'out', role, _engine=engine or (lambda home: home / 'sd-cli'), _models=lambda home: home / 'models',
                        _run=p, _now=c.now, _settings=settings or SET)
    return ok, detail, p, sorted(x.name for x in (tmp_path / 'out').glob('*.png'))


# ---- the small parts

def test_draw_size_full_scale_is_what_kaggle_draws():
    assert C.draw_size(1088, 1920, 1.0) == (1088, 1920)


def test_draw_size_rounds_to_the_models_multiple_and_never_grows():
    assert C.draw_size(1088, 1920, 0.5) == (544, 960)
    assert C.draw_size(1088, 1920, 0.75) == (816, 1440)
    assert C.draw_size(1088, 1920, 0.66) == (720, 1264)
    assert C.draw_size(1088, 1920, 3.0) == (1088, 1920) and C.draw_size(1088, 1920, 0.01) == (272, 480)
    assert all(v % C.MULTIPLE == 0 for v in C.draw_size(1080, 1920, 1.0)) and C.draw_size(1080, 1920, 1.0)[0] <= 1080


def test_seeds_are_the_kernels_seeds():
    """stills_kernel.py: manual_seed(int(jb.get('seed', 11)) + 101 * s)"""
    assert C.seed_of({'seed': 488}, 0) == 488 and C.seed_of({'seed': 531}, 2) == 733 and C.seed_of({}, 1) == 112


def test_plan_stills_keeps_the_written_order_master_first():
    assert [(j['name'], s) for j, s in C.plan(STORY['jobs'], 'stills')] == [('master', 0), ('a01', 0), ('a02', 0)]


def test_plan_remake_gives_every_line_one_try_before_anyone_gets_a_second():
    assert [(j['name'], s) for j, s in C.plan(REMAKE['jobs'], 'remake')] == [
        ('a05', 0), ('a05p', 0), ('a05i', 0), ('a05', 1), ('a05p', 1), ('a05i', 1), ('a05', 2)]
    assert C.plan([], 'remake') == []


def test_source_rules_match_the_kernel(monkeypatch, tmp_path):
    cut = world(monkeypatch, tmp_path)
    assert C.source_of({'name': 'master'}, 'O') == ('ref', str(cut / 'assets' / 'ref_base.png'))
    assert C.source_of({'src_out': 'master_0'}, 'O') == ('made', str(Path('O') / 'master_0.png'))
    assert C.source_of({'src': 'sb/fix/s1/master_0.png'}, 'O') == ('repo', str(cut / 'sb/fix/s1/master_0.png'))
    assert C.source_of({'src': 'https://x/y/a04_0.png'}, 'O') == ('url', 'https://x/y/a04_0.png')
    assert C.source_of({'src_out': 'master_0', 'src': 'other.png'}, 'O')[0] == 'made'      # the kernel checks src_out first


def test_command_is_a_four_step_reference_edit():
    c = C.command('/e/sd-cli', '/e/models', '/e/ref.png', 'PROMPT', 1088, 1920, 488, '/e/o.png', 4)
    assert c[0] == '/e/sd-cli' and c[c.index('-r') + 1] == '/e/ref.png' and c[c.index('-p') + 1] == 'PROMPT'
    assert c[c.index('--steps') + 1] == '4' and c[c.index('--cfg-scale') + 1] == '1.0'      # as on Kaggle: 4 steps, guidance 1.0
    assert c[c.index('-W') + 1] == '1088' and c[c.index('-H') + 1] == '1920' and c[c.index('-s') + 1] == '488'
    assert c[c.index('--diffusion-model') + 1].endswith('klein.gguf') and c[c.index('--llm') + 1].endswith('qwen.gguf')


def test_fits():
    assert C.fits(0, 0, 60) and C.fits(3000, 600, 3600) and not C.fits(3001, 600, 3600)


def test_verdict_stills_must_be_complete():
    assert C.verdict('stills', 22, 22, True) == (True, '22 pictures')
    assert C.verdict('stills', 22, 21, True) == (False, 'only 21 of 22 pictures were drawn')
    assert C.verdict('stills', 22, 0, False) == (False, 'the master picture was not drawn')


def test_verdict_remake_takes_what_there_is():
    assert C.verdict('remake', 30, 9, True) == (True, '9 of 30 pictures')
    assert C.verdict('remake', 30, 0, True) == (False, '0 of 30 pictures')


def test_engine_tag_depends_on_the_pin_and_the_processor():
    a, b = C.engine_tag('avx avx2 fma'), C.engine_tag('fma avx2 avx')
    assert a == b and a.startswith('doodles-cpu-engine-' + C.SDCPP_PIN[:10] + '-') and C.engine_tag('avx avx2 fma avx512f') != a


def test_settings_come_from_the_rules_file():
    s = C.settings()
    assert 0.25 <= float(s['stills_cpu_scale']) <= 1.0 and s['stills_cpu_budget_min'] > 0 and s['stills_cpu_remake_budget_min'] > 0


def test_model_list_is_the_same_model_family_as_kaggle():
    """Kaggle: black-forest-labs/FLUX.2-klein-4B. The second machine must not quietly become another model."""
    assert 'FLUX.2-klein-4B' in C.MODELS[0][0] and 'base' not in C.MODELS[0][0].lower() and C.STEPS == 4


# ---- the whole drawing step, with the stand-in program

def test_draws_every_still_like_the_kernel_would(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, STORY)
    assert ok and pngs == ['a01_0.png', 'a02_0.png', 'master_0.png'] and detail.startswith('3 pictures')
    assert p.arg(0, '-p') == 'SCENE: a market' and p.arg(1, '-p') == 'CHANGE ONLY: Leo points'     # prefix + prompt, as the kernel
    assert [p.arg(i, '-s') for i in range(3)] == ['488', '32', '33']
    from PIL import Image
    assert Image.open(tmp_path / 'out' / 'master_0.png').size == (1088, 1920)


def test_the_master_is_drawn_from_the_reference_frame_and_the_rest_from_the_master(monkeypatch, tmp_path):
    """The character lock: Leo and Mia come from assets/ref_base.png; every acting still edits this run's master."""
    world(monkeypatch, tmp_path)
    from PIL import Image
    seen = []
    class P(Program):
        def __call__(self, cmd, timeout):
            seen.append(Image.open(cmd[cmd.index('-r') + 1]).getpixel((5, 5))); return Program.__call__(self, cmd, timeout)
    c = Clock(); p = P(c)
    ok, _ = C.draw(STORY, tmp_path / 'out', 'stills', _engine=lambda h: h / 'sd-cli', _models=lambda h: h / 'models', _run=p, _now=c.now, _settings=SET)
    assert ok and seen[0] == (10, 20, 30) and seen[1] == (200, 120, 40) and seen[2] == (200, 120, 40)


def test_smaller_scale_draws_small_and_delivers_full_size(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, STORY, settings={**SET, 'stills_cpu_scale': 0.5})
    from PIL import Image
    assert ok and p.arg(0, '-W') == '544' and p.arg(0, '-H') == '960' and Image.open(tmp_path / 'out' / 'a01_0.png').size == (1088, 1920)


def test_a_missing_still_fails_the_stills_step(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, STORY, fail={3})
    assert not ok and detail.startswith('only 2 of 3 pictures were drawn') and pngs == ['a01_0.png', 'master_0.png']


def test_no_master_means_no_stills_and_no_wasted_drawing(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, STORY, fail={1})
    assert not ok and detail.startswith('the master picture was not drawn') and pngs == [] and len(p.cmds) == 1   # a01, a02 skipped: nothing to edit


def test_stills_budget_stops_before_the_job_limit(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    # 10 minutes a picture, 25 minute budget: two fit (20), a third would end at 30
    ok, detail, p, pngs = go(tmp_path, STORY, seconds=600, settings={**SET, 'stills_cpu_budget_min': 25})
    assert not ok and len(p.cmds) == 2 and 'only 2 of 3' in detail


def test_remake_stops_at_its_budget_with_one_try_per_line_first(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, REMAKE, role='remake', seconds=600, settings={**SET, 'stills_cpu_remake_budget_min': 35})
    assert ok and pngs == ['a05_0.png', 'a05i_0.png', 'a05p_0.png'] and detail.startswith('3 of 7 pictures')


def test_remake_uses_the_repo_master_and_the_downloaded_source(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, REMAKE, role='remake')
    assert ok and len(pngs) == 7 and p.arg(2, '-p') == 'CLOSE-UP: a jar' and [p.arg(i, '-s') for i in (0, 3, 6)] == ['531', '632', '733']


def test_remake_with_nothing_drawn_reports_failure(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    ok, detail, p, pngs = go(tmp_path, REMAKE, role='remake', fail=set(range(1, 8)))
    assert not ok and detail.startswith('0 of 7 pictures')


def test_set_up_failure_is_a_reason_not_a_crash(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    def broken(home): raise RuntimeError('engine build failed at cmake')
    ok, detail, p, pngs = go(tmp_path, STORY, engine=broken)
    assert not ok and 'could not be set up' in detail and 'engine build failed' in detail and p.cmds == []


def test_pictures_already_there_are_not_drawn_again(monkeypatch, tmp_path):
    world(monkeypatch, tmp_path)
    from PIL import Image
    (tmp_path / 'out').mkdir(); Image.new('RGB', (1088, 1920)).save(tmp_path / 'out' / 'master_0.png')
    ok, detail, p, pngs = go(tmp_path, STORY)
    assert ok and len(p.cmds) == 2
