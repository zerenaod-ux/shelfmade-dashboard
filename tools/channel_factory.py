"""E4 CHANNEL FACTORY (studio-private PLATFORM.md, built 2026-12-20 11:40 PM CT).

One command makes a new channel lane from the Doodles lane template (systems/_factory/template): rules.yml with the
variety guard, upload cap, repeat guard and trust level 1 wired in; cards.py and status.py; keys.json; the six stations
(check and publish with code, the other four as notes); the lane's tests; its two workflows STAGED inside the lane; and,
with --docs, a handbook and NEXT-QUEUE rows in the private docs repo. It changes NO live lane and no shared file.

  python tools/channel_factory.py new --slug eridoodles --name "Eri-Doodles" --niche "silly animal jokes" \
         --lang ti --style storybook [--slots "12:00, 21:00"] [--park] [--docs ../studio-private]
  python tools/channel_factory.py check --slug <slug>        run the lane's own tests (live or parked)
  python tools/channel_factory.py park --slug <slug>         move a live lane to systems/_parked/<slug>, workflows back
                                                             inside it (nothing deleted)
  python tools/channel_factory.py activate --slug <slug> --owner-done
                                                             move a parked lane to systems/<slug>, copy its workflows to
                                                             .github/workflows, print the BRANDS entry and kick.py lines

Owner-only steps are printed and never done here: make the channel, sign in once for the key, verify the channel, hours.
--root points at another checkout (tests use a temporary one)."""
import argparse, datetime, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
LIVE_NAMES = ('doodles', 'shelfmade', 'mindlore', 'howitticks', 'geary', 'eri', 'shared', 'playbook')


def now_ct():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('America/Chicago')).strftime('%Y-%m-%d %I:%M %p CT')
    except Exception:
        return datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')


def lane_dir(root, slug, parked):
    return root / 'systems' / '_parked' / slug if parked else root / 'systems' / slug


def find_lane(root, slug):
    for parked in (False, True):
        d = lane_dir(root, slug, parked)
        if (d / 'lane.json').is_file(): return d, parked
    raise SystemExit('no lane %r (looked in systems/%s and systems/_parked/%s)' % (slug, slug, slug))


def refuse_reason(root, slug):
    """Why this slug may not be made, or None. Pure enough to test."""
    if not re.fullmatch(r'[a-z][a-z0-9]{1,19}', slug): return 'slug must be 2 to 20 lowercase letters or digits, starting with a letter'
    if slug in LIVE_NAMES or slug.startswith('_'): return '%r is a live system or a reserved name' % slug
    for d in (root / 'systems' / slug, root / 'systems' / '_parked' / slug):
        if d.exists(): return '%s already exists (never overwritten)' % d.relative_to(root)
    yd = root / 'tools' / 'yt_direct.py'
    if yd.is_file() and re.search(r"^\s*'%s'\s*:" % re.escape(slug), yd.read_text(), re.M): return '%r is already a booking brand in tools/yt_direct.py' % slug
    return None


def render_text(t, v):
    for k in sorted(v, key=len, reverse=True): t = t.replace(k, v[k])
    return t


def new(a):
    root = Path(a.root).resolve(); why = refuse_reason(root, a.slug)
    if why: raise SystemExit('REFUSED: ' + why)
    dest = lane_dir(root, a.slug, a.park); state = 'parked' if a.park else 'staged (not active until the owner steps and activate)'
    v = {'__SLUG__': a.slug, '__UPPER__': a.slug.upper(), '__NAME__': a.name, '__NICHE__': a.niche, '__LANG__': a.lang,
         '__STYLE__': a.style, '__SLOTS__': a.slots, '__DATE__': now_ct(), '__STATE__': state,
         '__LANE_PATH__': str(dest.relative_to(root))}
    tpl = HERE / 'systems' / '_factory' / 'template'
    made = []
    for src in sorted(tpl.rglob('*.tmpl')):
        rel = src.relative_to(tpl)
        if rel.parts[0] == 'docs': continue
        out = dest / render_text(str(rel)[:-len('.tmpl')], v)
        out.parent.mkdir(parents=True, exist_ok=True); out.write_text(render_text(src.read_text(), v)); made.append(out)
    left = [str(p.relative_to(root)) for p in made if re.search(r'__[A-Z]+(_[A-Z]+)?__', p.read_text())]
    if left: raise SystemExit('template placeholder left in: %s' % left)
    print('LANE MADE', dest.relative_to(root), '|', len(made), 'files |', state)
    if a.docs:
        docs = Path(a.docs).resolve(); hb = docs / ('_parked' if a.park else '') / a.slug / 'HANDBOOK.md'
        if hb.exists(): print('handbook exists, kept as it is:', hb)
        else:
            hb.parent.mkdir(parents=True, exist_ok=True); hb.write_text(render_text((tpl / 'docs/HANDBOOK.md.tmpl').read_text(), v)); print('HANDBOOK', hb)
        q = docs / 'NEXT-QUEUE.json'
        if q.is_file():
            Q = json.loads(q.read_text()); key = ('_parked:' if a.park else '') + a.slug
            st = (lambda s: 'parked') if a.park else (lambda s: s)
            Q.setdefault(key, [[r, st(s)] for r, s in (
                ['Owner: make the channel, key, verify (lane.json owner_steps)', 'blocked:owner makes the channel'],
                ['Ideas station: demand radar on the niche (viral bank while under about 30 videos per family)', 'todo'],
                ['Script station: opening lab, fact check, title rules', 'todo'],
                ['Build station: the %s builder with the lane voice' % a.style, 'todo'],
                ['Activate: workflows, BRANDS entry, kick.py lines (channel_factory.py activate)', 'blocked:after the owner steps'],
                ['Learn station: leaving map, weekly experiment, posting hours', 'todo'])])
            q.write_text(json.dumps(Q, indent=1, ensure_ascii=False) + '\n'); print('NEXT-QUEUE rows under', key)
    print('OWNER STEPS (not done here):'); [print('  -', s) for s in json.loads((dest / 'lane.json').read_text())['owner_steps']]
    return dest


def check(a):
    d, _ = find_lane(Path(a.root).resolve(), a.slug)
    return subprocess.call([sys.executable, '-m', 'unittest', 'discover', '-s', str(d / 'tests'), '-p', 'test_*.py'])


def _set_state(d, state):
    p = d / 'lane.json'; L = json.loads(p.read_text()); L['state'] = state; L.setdefault('history', []).append('%s: %s' % (now_ct(), state))
    p.write_text(json.dumps(L, indent=1, ensure_ascii=False) + '\n')


def _repath(d, old, new_):
    for f in list((d / 'workflows').glob('*.yml')):
        f.write_text(f.read_text().replace(old + '/', new_ + '/'))


def park(a):
    root = Path(a.root).resolve(); d, parked = find_lane(root, a.slug)
    if parked: print('already parked:', d.relative_to(root)); return d
    k = json.loads((d / 'keys.json').read_text())
    for job in k['lane_jobs']:                                   # active workflows go back INSIDE the lane (kept, not deleted)
        w = root / '.github/workflows' / job
        if w.is_file(): shutil.move(str(w), str(d / 'workflows' / job))
    to = lane_dir(root, a.slug, True); to.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(d), str(to))
    _repath(to, 'systems/' + a.slug, 'systems/_parked/' + a.slug); _set_state(to, 'parked')
    print('PARKED', to.relative_to(root), '(nothing deleted; activate brings it back)'); return to


def activate(a):
    root = Path(a.root).resolve(); d, parked = find_lane(root, a.slug)
    if not a.owner_done: raise SystemExit('REFUSED: the owner steps in lane.json come first; pass --owner-done once they are done')
    if parked:
        to = lane_dir(root, a.slug, False); shutil.move(str(d), str(to)); _repath(to, 'systems/_parked/' + a.slug, 'systems/' + a.slug); d = to
    (root / '.github/workflows').mkdir(parents=True, exist_ok=True)
    for f in sorted((d / 'workflows').glob('*.yml')): shutil.copy2(str(f), str(root / '.github/workflows' / f.name))
    _set_state(d, 'active'); L = json.loads((d / 'lane.json').read_text())
    hh = [s.strip() for s in L['slots_chicago'].split(',')]
    print('ACTIVE', d.relative_to(root), '| workflows copied:', ', '.join(f.name for f in sorted((d / 'workflows').glob('*.yml'))))
    print("ADD to tools/yt_direct.py BRANDS (then rerun this lane's tests):")
    print("    '%s': {'channel': '<channel id>', 'token': 'YT_REFRESH_TOKEN_%s', 'approved': 'publish/approved-%s.json', 'buffer_state': 'publish/state-%s.json',"
          " 'state': 'data/%s/yt-api-state.json', 'slots': (%s), 'tail': '\\n\\n#Shorts'}," % (a.slug, a.slug.upper(), a.slug, a.slug, a.slug,
          ', '.join('(%d, %d)' % tuple(int(x) for x in h.split(':')) for h in hh)))
    print("ADD to kick.py: JOBS += [('yt-%s-shorts.yml', 11, 35, None)]; EVERY += [('sys-%s-status.yml', 240)]" % (a.slug, a.slug))
    return d


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0]); p.add_argument('--root', default=str(HERE))
    s = p.add_subparsers(dest='cmd', required=True)
    n = s.add_parser('new'); n.add_argument('--slug', required=True); n.add_argument('--name', required=True)
    n.add_argument('--niche', required=True); n.add_argument('--lang', default='en')
    n.add_argument('--style', required=True, choices=('storybook', 'whiteboard', '3d'))
    n.add_argument('--slots', default='12:00, 21:00'); n.add_argument('--park', action='store_true'); n.add_argument('--docs')
    for c in ('check', 'park', 'activate'):
        x = s.add_parser(c); x.add_argument('--slug', required=True)
        if c == 'activate': x.add_argument('--owner-done', action='store_true')
    a = p.parse_args(argv)
    r = {'new': new, 'check': check, 'park': park, 'activate': activate}[a.cmd](a)
    return r if isinstance(r, int) else 0


if __name__ == '__main__':
    sys.exit(main())
