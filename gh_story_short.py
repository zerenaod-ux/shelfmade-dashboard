"""Renders every not-yet-built MindLore story Short (story-shorts/mindlore/*.json) as a vertical 2D stick-man video and zips it for the review step: ml-story-<id>.zip (final.mp4, POST_THIS.txt)."""
import json, sys, os, shutil, subprocess
from pathlib import Path
BRAND = os.environ.get('BRAND', 'mindlore'); os.environ['BRAND'] = BRAND; os.environ.setdefault('CE_VOICE_ENGINE', 'edge'); sys.path.insert(0, '.')
def load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d
def _ft(t):
    try:
        import growth; return growth.fix_title(BRAND, t)
    except Exception: return t

def _fail(built, state, sid):
    """Skip rule: 2 failures park the script so it never blocks the queue (marker entries live in the built list)."""
    built.append('fail:' + sid)
    if built.count('fail:' + sid) >= 2 and sid not in built:
        built.append(sid); built.append('parked:' + sid); print('PARKED', sid, '(failed twice, queue moves on)', flush=True)
    state.write_text(json.dumps(built))

def _live_on():
    """MindLore videos use the LIVE DEMO look (owner decision 2026-11-08). Kill switch: publish/guard.json {"mindlore_live": false}. Any failure falls back to the old look so posting never stops."""
    if BRAND != 'mindlore': return False
    try: return bool(load('publish/guard.json', {}).get('mindlore_live', True))
    except Exception: return True

def _creative_on():
    """MindLore CREATIVE look (owner yes 2026-12-14, 7:26 PM CT): Mo acts the story in neon live drawings, no subtitles.
    Switch back: repo variable MINDLORE_CREATIVE=0, or publish/guard.json {"mindlore_creative": false}. Any failure falls
    back to the live-demo look, so posting never stops."""
    if BRAND != 'mindlore' or os.environ.get('MINDLORE_CREATIVE', '1') == '0': return False
    try: return bool(load('publish/guard.json', {}).get('mindlore_creative', True))
    except Exception: return True

if BRAND == 'mindlore':
    print(f"MindLore look: MINDLORE_CREATIVE={os.environ.get('MINDLORE_CREATIVE', '1')} -> creative={'on' if _creative_on() else 'off'}", flush=True)

CREATIVE_TITLES = Path('data/mindlore/creative-titles.json')   # the publisher posts these before older-style videos

def _make_creative(p, folder):
    sys.path.insert(0, 'mindlore_creative'); import plan as cplan
    cfg = cplan.plan(load(p, {})); cfgp = folder / 'lines.json'; cfgp.write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
    print('CREATIVE plan:', cfg['title'], '|', ' > '.join(cfg['order']), flush=True)
    vd = folder / 'voice'
    subprocess.run([sys.executable, 'mindlore_creative/voice_edge.py', str(cfgp), str(vd)], check=True, timeout=900)
    out = folder / 'ml2d_SHORT.mp4'
    subprocess.run([sys.executable, 'mindlore_creative/render.py', str(vd), str(out), str(cfgp)], check=True, timeout=2400)
    if not (out.is_file() and out.stat().st_size > 200000): raise RuntimeError('creative output missing/too small')
    (folder / 'ml2d-plan.json').write_text(json.dumps({'beats': [{'act': ln.get('beat', ''), 'bg': 'creative', 'props': []} for ln in cfg['lines']], 'look': 'creative'}))
    print('CREATIVE look used for', p.stem, flush=True)

def _make(ml2d, p, folder):
    folder.mkdir(parents=True, exist_ok=True)
    if _creative_on():
        try:
            _make_creative(p, folder); return
        except BaseException as e:
            print('CREATIVE failed, using the live-demo look:', str(e)[:300], flush=True)
            if isinstance(e, KeyboardInterrupt): raise
    if _live_on():
        try:
            import live_demo; out = folder / 'ml2d_SHORT.mp4'; live_demo.build(str(p), str(out))
            if out.is_file() and out.stat().st_size > 200000:
                plan = load(str(out) + '.plan.json', {}).get('beats', [])
                (folder / 'ml2d-plan.json').write_text(json.dumps({'beats': [{'act': b.get('kind', ''), 'bg': 'live', 'props': []} for b in plan], 'look': 'live-demo'}))
                print('LIVE-DEMO look used for', p.stem, flush=True); return
            raise RuntimeError('live demo output missing/too small')
        except BaseException as e:
            print('LIVE-DEMO failed, using the old look:', str(e)[:300], flush=True)
            if isinstance(e, KeyboardInterrupt): raise
    ml2d.build(str(p), folder, vert=True)

def main(n):
    state = Path('gh-state/built-story-shorts.json' if BRAND == 'mindlore' else 'gh-state/built-story-shorts-%s.json' % BRAND); state.parent.mkdir(exist_ok=True); built = load(state, [])
    todo = [p for p in sorted(Path('story-shorts/%s' % BRAND).glob('*.json')) if p.stem not in built][:n]
    Path('out').mkdir(exist_ok=True); made = 0
    import ml2d
    for p in todo:
        sid = p.stem; folder = Path('out/s_' + sid); shutil.rmtree(folder, ignore_errors=True); print('=== Building story Short', sid, flush=True)
        try: _make(ml2d, p, folder)
        except Exception as e: print('FAILED', sid, str(e)[:400], flush=True); _fail(built, state, sid); continue
        s = load(p, {}); import story_rules
        tags = ''
        try:
            import hashtags; tags = (hashtags.shelfmade if BRAND == 'shelfmade' else hashtags.mindlore)(s.get('hook', ''), 'short')
        except Exception: tags = '#psychology #MindLore #shorts'
        ev = story_rules.evidence_lines(s)
        text = _ft(s['public_title']) + '\n\n' + s['hook'] + '\n\n' + (s['send_line'] + '\n\n' if s.get('send_line') else '') + ('Evidence: ' + '; '.join(ev) + '\n\n' if ev else '') + ('Book: %s by %s. Classic books, explained on ShelfMade.\n\n' % (s.get('title', ''), s.get('author', '')) if BRAND == 'shelfmade' else 'MindLore: how your mind works, from real research.\n\n') + tags
        z = folder / 'zip'; z.mkdir(exist_ok=True); shutil.copy(folder / 'ml2d_SHORT.mp4', z / 'final.mp4'); (z / 'POST_THIS.txt').write_text(text)
        if load(p, {}).get('source_check') == 'unverified': (z / 'SOURCES_UNVERIFIED.txt').write_text('The strict source check could not match every claim to a real paper. Never auto-approved; the owner decides.\n')   # 2026-12-20
        if load(folder / 'ml2d-plan.json', {}).get('look') == 'creative':   # mark it so the publisher posts it first
            ct = load(CREATIVE_TITLES, []); ct.append(text.split('\n', 1)[0].strip()); CREATIVE_TITLES.parent.mkdir(parents=True, exist_ok=True)
            CREATIVE_TITLES.write_text(json.dumps(ct[-500:], indent=1, ensure_ascii=False))
        if load(folder / 'ml2d-plan.json', {}).get('look') == 'creative': (z / 'STYLE.txt').write_text('creative\n')   # posts first (publisher.creative_first)
        subprocess.run('cd %s && zip -q %s final.mp4 POST_THIS.txt%s' % (z, Path('out').resolve() / ('%s-story-%s.zip' % ('sm' if BRAND == 'shelfmade' else 'ml', sid)), (' STYLE.txt' if (z / 'STYLE.txt').is_file() else '') + (' SOURCES_UNVERIFIED.txt' if (z / 'SOURCES_UNVERIFIED.txt').is_file() else '')), shell=True, check=True)
        try:   # learning log: which scenes / actions / props this video used (story_learn.py matches it to real views later)
            plan = load(folder / 'ml2d-plan.json', {}).get('beats', []); lg = Path('data/story-learn-log-%s.json' % BRAND); L = load(lg, {'items': []})
            L['items'].append({'id': sid, 'look': load(folder / 'ml2d-plan.json', {}).get('look', 'old'), 'title': s.get('public_title', ''), 'theme': s.get('theme', ''), 'acts': sorted({b['act'] for b in plan}), 'bgs': sorted({b['bg'] for b in plan}), 'props': sorted({p['k'] for b in plan for p in b.get('props', [])}), 'hold': bool(load(folder / 'lines.json', {}).get('hold')), 'run': os.environ.get('GITHUB_RUN_ID', ''), 'vtest': str(s.get('vtest', '') or '')})   # 2026-12-21 'vtest': viewer-test arm ('' = plain arm of the same run)   # 2026-12-20 hold-beat arm for systems/mindlore/stations/learn/experiment.py
            L['items'] = L['items'][-300:]; lg.parent.mkdir(exist_ok=True); lg.write_text(json.dumps(L, indent=1))
        except Exception as e: print('learn log skipped:', str(e)[:100])
        built.append(sid); state.write_text(json.dumps(built)); made += 1; print('BUILT', sid, flush=True); shutil.rmtree(folder, ignore_errors=True)
    print('made', made); sys.exit(0 if made else 1)
if __name__ == '__main__': main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
