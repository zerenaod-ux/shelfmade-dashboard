"""Build one ShelfMade one-canvas whiteboard video: topic -> script (free AI) -> voice (free edge-tts, word times) -> canvas render.
Usage: python wb_build.py "topic" OUTDIR [minutes]    |   python wb_build.py --demo OUTDIR   (no AI, fixture script)
Test mode without network voice: WB_FAKE_VOICE=1 (silent audio, 0.36 s per word)."""
import json, os, re, sys, wave, subprocess
from pathlib import Path

VOICE0 = 1.0   # narration starts 1 s in, while the pencil writes the ShelfMade name
# HOOK OPEN (owner 2026-12-14): WB_HOOK_OPEN=1 makes a Short start on its first picture being drawn, the voice at 0.0 s,
# no title card and no subscribe card (see canvas_whiteboard.HOOK). Off by default until the owner approves the test.
def hook_open(kind): return kind == 'short' and os.environ.get('WB_HOOK_OPEN', '0') == '1'
# CREATIVE (owner 2026-12-14 test): WB_CREATIVE=1 on top of the hook open adds living pictures, ink splats, a moving camera,
# page-flip / path / dive scene changes, Pip the doodle buddy and a -16 LUFS voice (see wb_creative.py). Test runs only.
def creative_on(kind): return hook_open(kind) and os.environ.get('WB_CREATIVE', '0') == '1'
# STRONG OPEN (2026-12-20): a hook-open Short starts with its first picture FINISHED and the first sentence in big words.
# Reason and measurements: canvas_whiteboard.py STRONG OPEN. Off: WB_STRONG_OPEN=0 or systems/shelfmade/rules.yml strong_open: off.
def hold_beat(kind):
    """HOLD BEAT switch (2026-12-20, experiment 2 of idea A4). rules.yml hold_beat: on, off, or run_parity (on for builds whose
    GitHub run id is odd, so both daily Shorts of a build share it and the strong-open A/B, which splits short1/short2 inside
    a build, stays balanced across it). WB_HOLD_BEAT=1/0 forces it for a test run."""
    if not hook_open(kind) or os.environ.get('WB_HOLD_BEAT', '') == '0': return False
    if os.environ.get('WB_HOLD_BEAT', '') == '1': return True
    if os.environ.get('JOB', '') in ('series', 'second'): return True   # 2026-12-20 ~7:05 PM CT: series and second-life Shorts sit outside both A/B tests; series test 50704181068 (even run id) got no hold beat, so they always get it, like the strong open
    try:
        _s = Path(__file__).resolve().parent / 'systems' / 'shelfmade'
        if str(_s) not in sys.path: sys.path.insert(0, str(_s))
        import rules as _sr
        v = str(_sr.load().get('hold_beat', 'off')).lower()
        if v == 'run_parity':
            rid = os.environ.get('GITHUB_RUN_ID', '')
            return rid.isdigit() and int(rid) % 2 == 1
        return v == 'on'
    except Exception:
        return False


def tease_for(script, spec):
    """The hold beat's words: an open question about the LAST room, paid off when that room starts."""
    n = len(spec['panels'])
    if n < 2: return None
    last = str(script['panels'][-1].get('title', '')).strip() or 'the last one'
    return {'ask': 'Stay for #%d: %s' % (n, last), 'pay': '#%d: %s' % (n, last), 't0': 4.5, 't1': 10.5, 'pay_t': (float(spec['panels'][-1]['start']) if float(spec['panels'][-1]['start']) > 12.0 else None)}


def strong_open(kind):
    if not hook_open(kind) or os.environ.get('WB_STRONG_OPEN', '') == '0': return False
    if os.environ.get('WB_STRONG_OPEN', '') == '1': return True          # a test run can switch it on before the rule does
    if os.environ.get('JOB', '') in ('series', 'second'): return True   # 2026-12-20 6:5x PM CT: series and second-life Shorts sit outside the A/B test; series test 50701089076 opened on an empty canvas (self-review 7/10), so they always get the strong open
    try:
        _s = Path(__file__).resolve().parent / 'systems' / 'shelfmade'
        if str(_s) not in sys.path: sys.path.insert(0, str(_s))
        import rules as _sr
        v = str(_sr.load().get('strong_open', 'on')).lower()
        if v.startswith('short'): return os.environ.get('JOB', '') == v   # A/B: on for one of the two daily Shorts only
        return v != 'off'
    except Exception:
        return True
GAP = 1.4   # seconds of quiet between panels: the camera pulls back while the pen rests
RATE = '+8%'


def norm(w): return re.sub(r'[^a-z0-9]', '', w.lower())


def fake_voice(job):
    n = len(job['text'].split()); dur = n * 0.36
    with wave.open(str(job['wav']), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b'\x00\x00' * int(24000 * dur))
    toks = [{'text': t, 'start': i * 0.36, 'end': i * 0.36 + 0.3} for i, t in enumerate(job['text'].split())]
    Path(job['timing']).write_text(json.dumps({'tokens': toks, 'duration': dur}))


def voice(panels, work):
    jobs = [{'text': ' '.join(s['say'] for s in p['sentences']), 'wav': str(work / ('p%02d.wav' % i)), 'timing': str(work / ('p%02d.json' % i))} for i, p in enumerate(panels)]
    if os.environ.get('WB_FAKE_VOICE'):
        for j in jobs: fake_voice(j)
    else:
        import wb_voice
        return wb_voice.run(panels, work)
    return [json.loads(Path(j['timing']).read_text()) for j in jobs], [j['wav'] for j in jobs]


def locate(tokens, sentences):
    """Start time of every word of every sentence (matched in order against the voice's word times)."""
    tn = [norm(t['text']) for t in tokens]; ptr = 0; out = []
    total_words = sum(len(s['say'].split()) for s in sentences) or 1; seen = 0
    dur = tokens[-1]['end'] if tokens else 1.0
    for s in sentences:
        row = []
        for w in s['say'].split():
            nw = norm(w); hit = None
            for k in range(ptr, min(len(tn), ptr + 5)):
                if tn[k] == nw or (nw and tn[k].startswith(nw[:4]) and len(nw) > 3):
                    hit = k; break
            if hit is not None:
                row.append(tokens[hit]['start']); ptr = hit + 1
            else:
                row.append(dur * seen / total_words)
            seen += 1
        out.append(row)
    return out


def concat_audio(wavs, gap, out_wav):
    sil = out_wav.with_name('gap.wav')
    with wave.open(str(sil), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b'\x00\x00' * int(24000 * gap))
    lst = out_wav.with_name('concat.txt'); lead = out_wav.with_name('lead.wav')
    with wave.open(str(lead), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b'\x00\x00' * int(24000 * VOICE0))
    lst.write_text(("file '%s'\n" % lead.resolve() if VOICE0 > 0 else '') + ''.join("file '%s'\nfile '%s'\n" % (Path(w).resolve(), sil.resolve()) for w in wavs))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out_wav)], capture_output=True, text=True)
    if r.returncode: raise RuntimeError('audio join failed: ' + r.stderr[-300:])


def make_spec(script, timings):
    panels, t0 = [], VOICE0; moods, punches, caps = [], [], []
    for p, tm in zip(script['panels'], timings):
        word_t = locate(tm['tokens'], p['sentences']); items = []
        for si, s in enumerate(p['sentences']):
            say = s['say'].strip(); ts = t0 + word_t[si][0]
            moods.append((ts, 'think' if say.endswith('?') else 'wow' if (say.endswith('!') or any(ch.isdigit() for ch in say)) else 'happy' if si == len(p['sentences']) - 1 else 'idle'))
            if say.endswith('!') or (any(ch.isdigit() for ch in say) and si % 2 == 0): punches.append(ts + 0.2)
            ws = say.split()
            for g in range(0, len(ws), 3):
                grp = ws[g:g + 3]; times = [t0 + word_t[si][g + q] for q in range(len(grp))]
                end = (t0 + word_t[si][g + 3]) if g + 3 < len(ws) else times[-1] + 0.9
                caps.append({'t0': times[0], 't1': end, 'words': grp, 'times': times})
            it = s.get('item')
            if not it: continue
            ws = [norm(w) for w in s['say'].split()]
            try: k = ws.index(norm(it['anchor']))
            except ValueError: k = 0
            d = dict(it); d.pop('anchor', None)
            d['_say'] = say; d['_room'] = ' '.join(str(x.get('say') or '') for x in p['sentences'])   # 2026-12-20: the canvas checks a swapped picture against the words (no Castle under a shield line)
            d['t'] = t0 + max(0.0, word_t[si][0] - 0.05)   # the pen starts when the sentence starts and keeps drawing through it
            items.append(d)
        panels.append({'title': p['title'], 'tag': p.get('tag') or 'Level %d' % (len(panels) + 1), 'items': items, 'start': t0})
        t0 += tm['duration'] + GAP
    spec = {'duration': t0 + 1.5, 'gap': GAP, 'panels': panels, 'moods': moods, 'punches': sorted(punches), 'captions': caps}
    try:   # STRONG OPEN headline: the first sentence, with the time each word is spoken (canvas_whiteboard._build_head)
        s0 = script['panels'][0]['sentences'][0]['say'].strip(); wt = locate(timings[0]['tokens'], script['panels'][0]['sentences'])[0]
        ws = s0.split(); tt = [VOICE0 + wt[q] for q in range(len(ws))]
        s1 = locate(timings[0]['tokens'], script['panels'][0]['sentences'])
        end = (VOICE0 + s1[1][0] - 0.1) if len(s1) > 1 and s1[1] else tt[-1] + 0.8
        spec['headline'] = {'words': ws, 'times': tt, 'end': max(min(end, tt[-1] + 1.0), 2.8)}   # on screen at least the first 2.8 s
    except Exception as e:
        print('headline skipped:', str(e)[:120], flush=True)
    return spec


RULES = {'short': {'min': 18.0, 'max': 38.0, 'vertical': True},   # vidIQ 2026-12-09: winners 19-26 s kept 60-70% watched; was 40-59 s
          'long': {'min': 480.0, 'max': 598.0, 'vertical': False}}   # owner 2026-11-22: Short 40-60 s, long 8-10 min (total incl. name intro + subscribe card)
HASH = '#ShelfMade #learn #explained #didyouknow'


def fix_title(t):
    import re as _re
    t = _re.sub(r'\s+', ' ', str(t)).strip().strip('"')
    emo = _re.findall(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', t)
    t = _re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]', '', t).strip(' -:')
    import wb_writer as _w
    if not _w.book_mode() and not _re.match(r'(?i)^(how|why)\b', t): t = 'Why ' + t[0].lower() + t[1:] if t else 'Why it works'
    return (t[:88] + ' ' + (emo[0] if emo else '\U0001F4A1')).strip()


def parent_line(script):
    try:
        h = json.loads((Path(__file__).parent / 'data' / 'wb-history.json').read_text())
        for x in h:
            if x['topic'] == script.get('topic') and x.get('parent'): return '\nThis is part 2 of: %s\n' % x['parent']
    except Exception: pass
    return ''


def post_text(script, spec, kind):
    title = fix_title(script['title']); sents = [s['say'] for p in script['panels'] for s in p['sentences']]
    if kind == 'short':
        import wb_writer as _w
        if _w.book_mode():   # vidIQ 2026-12-09: give a reason to share (0 shares on most Shorts)
            return title + '\n\n' + ' '.join(sents[:2]) + '\n\nSend this to someone who needs this line today.\nFollow ShelfMade: one classic book, one bold line, every day.\n\n#books #philosophy #classicbooks #ShelfMade #shorts\n'
        return title + '\n\n' + ' '.join(sents[:2]) + parent_line(script) + '\nFollow ShelfMade for a new idea every day.\n\n' + HASH + '\n'
    ch, k = [], 0
    for pi, (p, sp) in enumerate(zip(script['panels'], spec['panels'])):
        if pi % 3 == 0:
            s = int(sp['start']) if pi else 0; ch.append('%d:%02d %s' % (s // 60, s % 60, p['title']))
    desc = ' '.join(sents[:3]) + '\n\nChapters:\n' + '\n'.join(ch) + parent_line(script) + '\nSubscribe to ShelfMade for a new idea every day.\n\n' + HASH
    return '--- TITLE ---\n' + title + '\n--- DESCRIPTION ---\n' + desc + '\n'


def build(script, outdir, fps=30, kind='long'):
    global GAP, VOICE0
    hook = hook_open(kind); VOICE0 = 0.0 if hook else 1.0
    GAP = 0.8 if kind == 'short' else 1.4   # 2026-12-10: a 1.4 s pause is 5% of a 28 s Short; keep Shorts moving
    rule = dict(RULES[kind], min=40.0, max=60.0) if hook else RULES[kind]; vertical = rule['vertical']   # 2026-12-14 hook-open test only: 40-60 s
    out = Path(outdir); work = out / 'work'; work.mkdir(parents=True, exist_ok=True)
    timings, wavs = voice(script['panels'], work)
    extra = (1.5 + 1.2) if hook else (2.0 + 1.5 + 2.4 + VOICE0)      # intro, spec tail, subscribe card (hook: tail and loop only)
    while len(script['panels']) > 2 and VOICE0 + sum(t['duration'] + GAP for t in timings) + extra > rule['max']:
        k = max(1, len(script['panels']) // 2)   # drop a middle panel; hook and ending stay
        for l in (script['panels'], timings, wavs): del l[k]
    (out / 'script.json').write_text(json.dumps(script, indent=1))
    spec = make_spec(script, timings)
    spec['strong_open'] = strong_open(kind)
    if hold_beat(kind):
        spec['tease'] = tease_for(script, spec); print('HOLD BEAT on:', spec['tease'], flush=True)
    import wb_cover, re as _re
    _t = fix_title(script['title']); _e = _re.findall(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', _t)
    spec['cover'] = {'title': _re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]', '', _t).strip(), 'emoji': _e[0] if _e else '\U0001F4A1'}
    spec['accent'] = list(wb_cover.accent_for(spec['cover']['title']))
    (out / 'spec.json').write_text(json.dumps(spec, indent=1))
    import canvas_whiteboard
    canvas_whiteboard.configure(vertical, 6, hook=hook, creative=creative_on(kind))
    total = spec['duration'] + canvas_whiteboard.END
    if not rule['min'] <= total <= rule['max']:
        raise SystemExit('LENGTH %.0f s outside the %s rule %.0f-%.0f s: try again' % (total, kind, rule['min'], rule['max']))
    audio = work / 'narration.wav'; concat_audio(wavs, GAP, audio)
    import wb_sound
    canvas_whiteboard.configure(vertical, max((len(p.get('items', [])) for p in spec.get('panels', [])), default=6))
    _r = canvas_whiteboard.Renderer(spec)
    import cv2; cv2.imwrite(str(out / 'cover.jpg'), _r.frame(canvas_whiteboard.INTRO - 0.05) if not hook else _r._card(0.0, [(canvas_whiteboard.BRAND, 'k', 0.56)], 0.2, 1.5, cover=True), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if hook: _r = canvas_whiteboard.Renderer(spec)   # the cover frame advanced the drawing; start the video fresh
    ev = [(x['start'], x['dur'], x['kind']) for x in _r.items if x['kind'] != 'frame']
    ev += [] if hook else [(0.2, 1.4, 'text'), (spec['duration'] + 0.1, 1.8, 'text')]
    ev += _r.creative_events()
    try:
        audio = wb_sound.mix(audio, ev, total, work / 'mixed.wav')
    except Exception as e:
        print('sound skipped:', e)
    mp4 = out / 'WHITEBOARD.mp4'
    canvas_whiteboard.render(spec, mp4, audio, fps=fps, vertical=vertical, progress=lambda i, n: print('render %d/%d' % (i, n), flush=True))
    (out / 'POST_THIS.txt').write_text(post_text(script, spec, kind))
    if creative_on(kind):   # 2026-12-14: marks the new style so the publisher can post it first (CREATIVE_FIRST)
        (out / 'STYLE.txt').write_text('creative\n')
    return mp4


def main(argv):
    kind = 'short' if 'short' in argv else 'long'
    argv = [a for a in argv if a not in ('short', 'long')]
    import wb_writer
    if argv and argv[0] == '--demo':
        script = dict(wb_writer.DEMO, panels=[wb_writer.clean_panel(p) for p in wb_writer.DEMO['panels']]); outdir = argv[1]
    else:
        topic, outdir = argv[0], argv[1]; minutes = float(argv[2]) if len(argv) > 2 else 9
        script = wb_writer.write(topic, 1 if kind == 'short' else minutes, short=(kind == 'short'), cache=os.environ.get('WB_CACHE'))
    # ROOM TITLES (2026-12-20): a generic room name ("The Room", "Next idea") never reaches the video or the hold beat;
    # it is rewritten from the room's own words, no model needed. systems/shelfmade/stations/script/room_titles.py
    if kind == 'short' and '--demo' not in sys.argv:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent / 'systems' / 'shelfmade' / 'stations' / 'script'))
            import room_titles
            script = room_titles.fix(script)
            if script.get('room_titles'): print('ROOM TITLES fixed', json.dumps(script['room_titles'], ensure_ascii=False), flush=True)
        except Exception as _e:
            print('ROOM TITLES skipped:', str(_e)[:160], flush=True)
    # TITLE LAB (studio idea D4, 2026-12-20): several titles with the SAME claim, filtered by the variety guard, scored blind
    # against this channel's most and least viewed Shorts (YouTube views); the writer's title stays unless one scores higher.
    # systems/shelfmade/stations/script/title_lab.py. Off: systems/shelfmade/rules.yml title_lab: off.
    if kind == 'short' and '--demo' not in sys.argv:
        try:
            _sys = Path(__file__).resolve().parent / 'systems' / 'shelfmade'
            sys.path[:0] = [str(_sys), str(_sys / 'stations' / 'script'), str(_sys.parent / 'shared')]
            import title_lab, rules as _sr, llm as _llm
            _rl = _sr.load()
            if str(_rl.get('title_lab', 'on')).lower() != 'off' and wb_writer.book_mode():
                import lab_ask   # 2026-12-20: Gemini then llm.py, spaced, retried, and logged when it falls to local rules
                script = title_lab.apply(script, lab_ask.make('title lab', 0.8, 700), int(_rl.get('title_lab_candidates', 6)))
                _tr = script.get('title_lab', {})
                _hp = Path(__file__).resolve().parent / 'data' / 'wb-history.json'
                try: _hist = json.loads(_hp.read_text())
                except Exception: _hist = []
                if title_lab.remember(_hist, script, _tr): _hp.write_text(json.dumps(_hist, indent=1, ensure_ascii=False))
                print('TITLE LAB', json.dumps({'picked': _tr.get('picked'), 'score': _tr.get('picked_score'), 'writer': _tr.get('writer'),
                                               'writer_score': _tr.get('writer_score'), 'by': _tr.get('by'), 'models': lab_ask.summary(),
                                               'dropped': [c.get('dropped') for c in _tr.get('candidates', []) if c.get('dropped')]}, ensure_ascii=False), flush=True)
        except Exception as _e:
            print('TITLE LAB skipped:', str(_e)[:160], flush=True)
    # OPENING LAB (studio idea A1, 2026-12-20): for a ShelfMade Short, write several first sentences, score them, speak
    # the best. systems/shelfmade/stations/script/opening_lab.py. It can only keep or improve the writer's sentence and
    # any failure leaves the script as written (owner: keep posting). Off: systems/shelfmade/rules.yml opening_lab: off.
    if kind == 'short' and '--demo' not in sys.argv:
        try:
            _sys = Path(__file__).resolve().parent / 'systems' / 'shelfmade'
            sys.path[:0] = [str(_sys), str(_sys / 'stations' / 'script'), str(_sys.parent / 'shared')]
            import opening_lab, rules as _sr, llm as _llm
            _rl = _sr.load()
            if str(_rl.get('opening_lab', 'on')).lower() != 'off' and wb_writer.book_mode():
                _hp = Path(__file__).resolve().parent / 'data' / 'wb-history.json'
                try: _hist = json.loads(_hp.read_text())
                except Exception: _hist = []
                _last = int(_rl.get('opening_no_repeat_last', 8))
                import lab_ask
                script = opening_lab.apply(script, lab_ask.make('opening lab', 0.9, 900), int(_rl.get('opening_lab_candidates', 5)),
                                           opening_lab.recent_patterns(_hist, _last) if _last > 0 else [],
                                           opening_lab.SLOTS.get(os.environ.get('JOB', ''), 0))   # 2026-12-21: sibling Shorts of one run
                _r = script.get('opening_lab', {})
                if opening_lab.remember(_hist, script, _r):   # OPENING VARIETY: the next build sees this pattern (a test build never saves the history file)
                    _hp.write_text(json.dumps(_hist, indent=1, ensure_ascii=False))
                print('OPENING LAB', json.dumps({'picked': _r.get('picked'), 'total': _r.get('picked_total'), 'writer': _r.get('writer_line'),
                                                 'writer_total': _r.get('writer_total'), 'by': _r.get('by'), 'models': lab_ask.summary(), 'n': len(_r.get('candidates', [])), 'pattern': _r.get('pattern'), 'recent': _r.get('recent_patterns'), 'slot': _r.get('slot')}, ensure_ascii=False), flush=True)
        except Exception as _e:
            print('OPENING LAB skipped:', str(_e)[:160], flush=True)
    # 2026-12-20 SECOND LIFE (idea B6): a rebuilt book must not look like its old Short: a new title (variety guard rules);
    # the workflow then records the old thumbnail in the cover history so the upload picks a frame far from it.
    if kind == 'short' and 'SECOND LIFE:' in str(script.get('topic', '')):
        try:
            _sys = Path(__file__).resolve().parent / 'systems' / 'shelfmade'
            sys.path[:0] = [str(_sys / 'stations' / 'ideas'), str(_sys), str(_sys.parent / 'shared')]
            import second_life, llm as _llm
            _hp = Path(__file__).resolve().parent / 'data' / 'wb-history.json'
            _c = next((x.get('second_life') for x in reversed(json.loads(_hp.read_text())) if x.get('topic') == script.get('topic') and x.get('second_life')), None)
            if _c:
                script, _note = second_life.ensure_new_title(script, _c['old_title'], lambda s, p: _llm.json_call(s, p, temperature=0.9, max_tokens=500))
                script['second_life'] = dict(_c, title_note=_note)   # the workflow's --record step stores the old cover hash (committed)
                print('SECOND LIFE', json.dumps({'of': _c['of'], 'old': _c['old_title'], 'new': script.get('title'), 'note': _note}, ensure_ascii=False), flush=True)
        except Exception as _e:
            print('SECOND LIFE check skipped:', str(_e)[:160], flush=True)
    # 2026-12-20 ~7 PM CT WRITER QUALITY: room titles that say what the room teaches, filler lines cut, every line proofread
    # for grammar (free model through systems/shared/ai.py, local rules always). After the labs, which can change the first
    # line. systems/shelfmade/stations/script/quality.py. Off: systems/shelfmade/rules.yml quality: off.
    if kind == 'short' and '--demo' not in sys.argv:
        try:
            _sys = Path(__file__).resolve().parent / 'systems' / 'shelfmade'
            sys.path[:0] = [str(_sys), str(_sys / 'stations' / 'script'), str(_sys.parent / 'shared')]
            import quality, rules as _sr
            if str(_sr.load().get('quality', 'on')).lower() != 'off':
                import lab_ask
                script = quality.check(script, lab_ask.make('grammar', 0.1, 1500))
                # 2026-12-21 9:30 AM CT DRAWINGS: every picture matches its room's line, at most one sticky note per Short
                # (systems/shelfmade/stations/script/pictures.py; the Dec 21 read-back found Fog/Targets/Hall/Loop as notes, a ruler for Rules)
                # 2026-12-22 DRAWINGS ROUND 4: the picture is chosen from the MEANING of the line (stations/script/see.py),
                # looked up by name in an honest picture set, and a line with no sure picture shows its own words. Then a
                # model looks at the rendered board (frame_judge.py) and may only remove a picture. The words-first path of
                # rounds 1 to 3 (pictures.py) is parked: systems/shelfmade/rules.yml `pictures: words` brings it back.
                try:
                    _pr = _sr.load()
                    if str(os.environ.get('WB_PICTURES') or _pr.get('pictures', 'meaning')).lower() == 'words':   # WB_PICTURES: the workflow input, for test builds
                        import pictures
                        script = pictures.apply(script, lab_ask.make('pictures', 0.2, 2500))
                    else:
                        import see
                        script = see.apply(script, lab_ask.make('see', 0.1, 3500), symbols=str(_pr.get('picture_symbols', 'on')).lower() != 'off')
                        # 2026-12-22 coverage: a room under its picture floor gets its words-only lines rewritten once around a
                        # drawable object (see.repair; rules.yml picture_coverage). Before the frame judge and before the voice.
                        if str(_pr.get('picture_coverage', 'on')).lower() != 'off':
                            script = see.repair(script, lab_ask.make('see-rewrite', 0.6, 1500), seed=str(script.get('topic') or script.get('title') or ''))
                            print('COVERAGE', json.dumps(script['quality']['pictures'].get('coverage'), ensure_ascii=False), flush=True)
                        if str(_pr.get('frame_judge', 'on')).lower() != 'off':
                            _env = {k: os.environ.get(k) for k in ('WB_FAKE_VOICE', 'WB_HOOK_OPEN', 'WB_CREATIVE')}
                            _glob = (globals().get('GAP'), globals().get('VOICE0'))
                            try:
                                import frame_judge
                                script = frame_judge.apply(script)
                            finally:
                                for _k, _v in _env.items():
                                    if _v is None: os.environ.pop(_k, None)
                                    else: os.environ[_k] = _v
                                globals()['GAP'], globals()['VOICE0'] = _glob
                            print('FRAME JUDGE', json.dumps(script['quality'].get('frame_judge'), ensure_ascii=False), flush=True)
                    print('PICTURES', json.dumps(script['quality'].get('pictures'), ensure_ascii=False), flush=True)
                except Exception as _pe:
                    print('PICTURES skipped:', str(_pe)[:160], flush=True)
                print('QUALITY', json.dumps(script.get('quality'), ensure_ascii=False), flush=True)
        except Exception as _e:
            print('QUALITY skipped:', str(_e)[:160], flush=True)
    # 2026-12-20 SERIES (idea B2): "(Part k/3)" in the title and a spoken end line pointing to the next part; the final
    # title is saved on this build's history entry so the next part avoids the same idea. systems/shelfmade/stations/ideas/series.py
    if kind == 'short' and str(script.get('topic', '')).startswith('SERIES PART'):
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent / 'systems' / 'shelfmade' / 'stations' / 'ideas'))
            import series
            script = series.finish(script)
            _hp = Path(__file__).resolve().parent / 'data' / 'wb-history.json'
            _h = json.loads(_hp.read_text())
            for _e in reversed(_h):
                if isinstance(_e, dict) and _e.get('topic') == script.get('topic'):
                    _e['series_claim'] = script.get('title'); break
            _hp.write_text(json.dumps(_h[-300:], indent=1))   # a test build never saves the history file (workflow), so this is safe
            print('SERIES', json.dumps(script.get('series'), ensure_ascii=False), script.get('title'), flush=True)
        except Exception as _e:
            print('SERIES finish skipped:', str(_e)[:160], flush=True)
    print('BUILT', build(script, outdir, kind=kind))


if __name__ == '__main__':
    main(sys.argv[1:])
