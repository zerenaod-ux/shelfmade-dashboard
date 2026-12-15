"""ShelfMade CREATIVE test switch (owner 2026-12-14): living pictures, splats, scene changes, Pip. Off for the daily run."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import canvas_whiteboard as cw
import wb_creative


def _spec():
    def it(t, name): return {'t': t, 'kind': 'icon', 'name': name, 'label': name}
    return {'duration': 20.0, 'gap': 0.8, 'moods': [(1.0, 'wow'), (6.0, 'think')], 'punches': [1.2],
            'captions': [], 'panels': [
                {'title': 'One', 'tag': 'Level 1', 'start': 0.0, 'items': [it(0.5, 'phone'), it(3.0, 'clock')]},
                {'title': 'Two', 'tag': 'Level 2', 'start': 7.0, 'items': [it(7.2, 'coin'), it(9.5, 'heart')]},
                {'title': 'Three', 'tag': 'Level 3', 'start': 13.0, 'items': [it(13.2, 'key'), it(15.5, 'sun')]}]}


def test_creative_is_off_unless_asked():
    cw.configure(True, 4, hook=True, creative=False)
    assert cw.CREATIVE is False and cw.DOORS is True
    cw.configure(True, 4, hook=False, creative=True)      # creative needs the hook-open test
    assert cw.CREATIVE is False and cw.DOORS is True


def test_creative_render_has_scene_changes_and_moving_pictures():
    try:
        cw.configure(True, 4, hook=True, creative=True)
        assert cw.CREATIVE and not cw.DOORS
        r = cw.Renderer(_spec())
        assert r.morphs and r.pans and not r.flips      # morph, then path (2 changes for 3 rooms)
        assert not r._caps                              # no subtitles in creative mode
        frames = {t: r.frame(t) for t in np.arange(0.0, 6.0, 1 / 30)}
        assert all(f.shape == (cw.H, cw.W, 3) for f in frames.values())
        assert r.alive and r.splats and all(s['done'] for s in r.splats)
        a, b = frames[min(frames, key=lambda t: abs(t - 5.0))], frames[min(frames, key=lambda t: abs(t - 5.3))]
        assert np.abs(a.astype(int) - b.astype(int)).sum() > 0                # pictures keep moving after they are drawn
        assert [e for e in r.creative_events() if e[2] == 'splat']
    finally:
        cw.configure(True, 4, hook=False, creative=False)


def test_morph_ends_on_the_new_page():
    old = np.zeros((640, 360, 3), np.uint8); new = np.full((640, 360, 3), 255, np.uint8)
    assert wb_creative.morph(old, new, 0.0).mean() < 40 and wb_creative.morph(old, new, 1.0).mean() > 240


def test_page_flip_reveals_the_new_page():
    old = np.zeros((640, 360, 3), np.uint8); new = np.full((640, 360, 3), 255, np.uint8)
    assert wb_creative.page_flip(old, new, 0.0).mean() < 40
    assert wb_creative.page_flip(old, new, 1.0).mean() > 200


def test_label_names_the_picture():
    """Final round 2026-12-14: 'Compass' was shown under a target and under a map, 'Pen' under a page."""
    import canvas_whiteboard as c
    assert c.cr_label('Compass', '🎯') == 'Target' and c.cr_label('Compass', '🗺') == 'Map' and c.cr_label('Pen', '📄') == 'Page'
    assert c.cr_label('Goal', '🎯') == 'Goal' and c.cr_label('$2,000', '💰') == '$2,000' and c.cr_label('Emerson', '🧍') == 'Emerson'
    assert c.cr_label('', '⚙') == 'Gear' and c.cr_label('Planner', '📅', 'calendar') == 'Planner'
    assert c.cr_label('Pause', '🕰', 'clock') == 'Pause' and c.cr_label('Key', '🕰') == 'Clock' and c.cr_label('tractor', '🚜') == 'Tractor'   # 'MANTELPIECE' is not a man
    assert c.cr_label('', '', 'bridge') == 'Bridge'


def test_round10_lone_words_become_pictures_or_notes():
    import canvas_whiteboard as c
    assert c.CR_WORD_EMOJI['action'] and c.CR_WORD_EMOJI['seed']
    w = c.cr_word_emoji('Seeds')
    assert w in ('', '🌱')            # '' only where the emoji font is not installed
    assert c.cr_word_emoji('zzzz') == ''


def test_round11_labels_cut_at_word_boundary():
    import wb_writer as w
    assert w.short_label('Launching rocket') == 'Launching' and w.short_label('Peaceful mind') == 'Peaceful mind'
    assert w.short_label('Supercalifragilistic') == 'Supercalifragi'


def test_room_tag_never_cut_inside_a_word():
    import wb_writer
    assert wb_writer.short_tag('12 cookies') == '12 cookies'
    assert wb_writer.short_tag('12 chocolate cookies') == '12'
    assert wb_writer.short_tag('twelve cookies') == 'twelve'
    assert wb_writer.short_tag('null') is None
