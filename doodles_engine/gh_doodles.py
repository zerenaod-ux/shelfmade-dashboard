"""GitHub runner: makes AnimationDoodles Shorts with NO Mac. story (Gemini) -> Kaggle free GPU (voices, pictures, word timing) -> Kaggle LatentSync lip-sync -> CPU render -> release doodles-*.
Usage: python doodles_engine/gh_doodles.py [N]   (env: GEMINI_API_KEY, KAGGLE_API_TOKEN). Posts nothing: a review Issue is opened afterwards by review_publish.py.
State committed by the workflow: data/doodles/used.json, data/doodles/story_pool.json."""
import datetime, json, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; DATA = ROOT / 'data/doodles'; DATA.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE)); import stories
USED = DATA / 'used.json'; POOL = DATA / 'story_pool.json'; OUT = ROOT / 'out'; OUT.mkdir(exist_ok=True)
EXPLAIN = {'sunk-cost-soup': 3, 'zeigarnik-tabs': 2, 'choice-overload': 3}
TAGS = '#psychology #mindset #animation #relatable #AnimationDoodles #Shorts'
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def jl(p, d):
    try: return json.loads(Path(p).read_text())
    except (OSError, ValueError): return d
def fits_rules(s):
    """2026-12-11: a story outside the current dialogue rules (e.g. over MAX_WORDS) is skipped, not allowed to crash the run."""
    try:
        __import__('dialogue_quality').require_story(s); return True
    except Exception:
        return False


def unused():
    used = set(jl(USED, [])); ok = [s for s in jl(POOL, []) if s.get('style') == 'v2' and s.get('dialogue_policy') == __import__('dialogue_quality').POLICY and s['id'] not in used and fits_rules(s)]
    if os.environ.get('DOODLES_ACTION_STORIES', '1') == '1': ok = [s for s in ok if s.get('place')]   # TALK (2026-12-12): only the new action-comedy stories (they name their place); old podcast stories wait
    return ok   # owner 2026-11-10: only the new simple/funny style is produced (old stories archived in story_pool_old.json)
FAILS = DATA / 'fails.json'; KSTAT = DATA / 'kaggle-status.json'


def _state_push(msg, fn):
    """Commit + push the Doodles state files. NEVER throws away the story pool: on a conflict start from the newest remote, keep our pool, redo the used-list change (fn)."""
    files = [str(p) for p in (USED, POOL, FAILS, KSTAT) if Path(p).exists()]
    try:
        subprocess.run(['git', 'config', 'user.name', 'doodles-bot']); subprocess.run(['git', 'config', 'user.email', 'bot@users.noreply.github.com'])
        subprocess.run(['git', 'add', '-f', *files])
        if not subprocess.run(['git', 'diff', '--cached', '--quiet']).returncode: return
        subprocess.run(['git', 'commit', '-qm', msg])
        from git_heal import heal
        for _ in range(4):
            heal()
            ok = subprocess.run('git pull --rebase --autostash -q', shell=True).returncode == 0
            heal()   # 2026-12-09: an autostash that cannot be re-applied must not leave the repo stuck
            if ok and subprocess.run('git push -q', shell=True).returncode == 0: return
            subprocess.run('git rebase --abort', shell=True, stderr=subprocess.DEVNULL)
            pool = POOL.read_text() if POOL.exists() else None; fails = jl(FAILS, {}); kst = KSTAT.read_text() if KSTAT.exists() else None
            subprocess.run('git fetch -q origin', shell=True)
            ru = subprocess.run('git show origin/master:data/doodles/used.json', shell=True, capture_output=True, text=True).stdout
            subprocess.run('git reset -q --hard origin/master', shell=True)
            try: remote_used = json.loads(ru or '[]')
            except ValueError: remote_used = []
            USED.write_text(json.dumps(fn(remote_used)))
            if pool is not None: POOL.write_text(pool)
            FAILS.write_text(json.dumps(fails))
            if kst is not None: KSTAT.write_text(kst)
            subprocess.run(['git', 'add', '-f', *[str(p) for p in (USED, POOL, FAILS, KSTAT) if Path(p).exists()]])
            subprocess.run(['git', 'commit', '-qm', msg])
            time.sleep(4)
    except Exception as e: log('state push skipped', e)


def mark_used(sid):
    """Record the story as used BEFORE building and push at once, so a lost/late state push can never cause a rebuild."""
    fn = lambda u: u if sid in u else u + [sid]
    USED.write_text(json.dumps(fn(jl(USED, [])))); _state_push('doodles: reserve ' + sid, fn)


def kstatus(ok):
    """Remember if the Kaggle GPU stage worked (the Health canary reads this; 2 failures in a row = outage alert)."""
    k = jl(KSTAT, {})
    KSTAT.write_text(json.dumps({'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'ok': bool(ok), 'fails_in_row': 0 if ok else int(k.get('fails_in_row', 0)) + 1}))


def release_used(sid, why):
    """A story that FAILED to build must not be lost: give it back so a later run retries it. After 3 failed tries it stays used (bad story)."""
    f = jl(FAILS, {}); f[sid] = int(f.get(sid, 0)) + 1; FAILS.write_text(json.dumps(f))
    fn = (lambda u: [x for x in u if x != sid]) if f[sid] < 3 else (lambda u: u if sid in u else u + [sid])
    USED.write_text(json.dumps(fn(jl(USED, [])))); _state_push('doodles: release ' + sid + ' (' + why + ')', fn)


def note_held(sid, why):
    f = ROOT / 'data/doodles/held.json'; cur = jl(f, []); cur.append({'id': sid, 'date': datetime.date.today().isoformat(), 'why': why}); f.write_text(json.dumps(cur[-60:], indent=1))


def run(*a, **k): return subprocess.run([sys.executable, *map(str, a)], **k)
def retry_needed(today=None):
    """2026-12-09: the afternoon run is a same-day retry only. It works when today's Kaggle stage failed."""
    k = jl(KSTAT, {})
    today = today or time.strftime('%Y-%m-%d', time.gmtime())
    at = str(k.get('at', ''))
    if at.startswith(today) and not k.get('ok', True):
        return True
    # 2026-12-11: GitHub dropped the 07:37 UTC morning run, and the retry then skipped too because
    # nothing had failed. Retry also when no Kaggle attempt was recorded since today's morning slot.
    if at < today + 'T07:00:00Z':
        return True
    # 2026-12-11: the 08:31 UTC run worked on Kaggle but every story was held, so the day had 0 Doodles.
    return k.get('made') == 0


RUN_START = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def main():
    if os.environ.get('DOODLES_RETRY_ONLY') == '1' and not retry_needed():
        log('same-day retry not needed: the morning run did not fail on Kaggle'); return
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    try:
        n = min(n, int(json.loads(open('publish/guard.json').read()).get('doodles_count', n)))   # selfcheck lowers this when the free Kaggle GPU runs short
    except Exception: pass
    (ROOT / 'data').mkdir(exist_ok=True)
    (ROOT / 'data/secrets.json').write_text(json.dumps({'GEMINI_API_KEY': os.environ.get('GEMINI_API_KEY', '')}))
    reserve=int(os.environ.get('DOODLES_STORY_RESERVE','3'))
    if len(unused()) < n + (2 if reserve else 0):
        log('writing new stories...'); run(HERE / 'story_writer.py', n + int(os.environ.get('DOODLES_STORY_RESERVE','3')))
    made = []
    tries = 0
    for s in unused():
        # 2026-12-11: try the next story when one is held for length, but never spend more than n+1 Kaggle GPU runs.
        if len(made) >= n or tries >= n + 1: break
        tries += 1
        from dialogue_quality import require_story
        require_story(s)
        if s['id'] in set(jl(USED, [])): log('already used, skip', s['id']); continue
        day = datetime.date.today().isoformat(); work = DATA / f"{day}-{s['id']}"; work.mkdir(exist_ok=True)
        st = dict(s); st['explain_shot'] = s.get('explain_shot', EXPLAIN.get(s['id'], 4)); (work / 'story.json').write_text(json.dumps(st, indent=1))
        mark_used(s['id']); log('MAKING', s['id'])
        t = time.time()
        if run(HERE / 'kaggle_make.py', work).returncode:
            log('Kaggle stage 1 failed for', s['id'], '- OUTAGE MODE: story given back, stopping this run so the GPU quota is not burned'); kstatus(False); release_used(s['id'], 'kaggle failed'); break
        kstatus(True)
        try:
            from dialogue_pacing import prepare as prepare_pacing
            log('dialogue pacing:',prepare_pacing(work))
            from render import build as measure_dialogue
            measure_dialogue(work)
        except Exception as error:
            log('dialogue duration held before lip-sync:',str(error));note_held(s['id'],'dialogue too long: '+str(error)[:160]);continue   # 2026-12-11: stays used. Giving a too-long story back made the same story fail run after run (Dec 10-11).
        # TALK (owner 2026-12-12): Leo and Mia move and talk in one model on the free Modal credit. Any failure falls back to the old render.
        talked = False
        tc = jl(str(DATA / 'talk-count.json'), {}); today = datetime.date.today().isoformat()
        cap = int(os.environ.get('DOODLES_TALK_PER_DAY', '1'))   # the free $30 a month must last the whole month
        if os.environ.get('DOODLES_TALK', '0') == '1' and os.environ.get('MODAL_TOKEN_ID') and tc.get(today, 0) < cap:   # off: too slow (2026-12-12)
            talked = run(HERE / 'talk_make.py', work).returncode == 0 and (work / 'short.mp4').is_file()
            tc[today] = tc.get(today, 0) + 1; (DATA / 'talk-count.json').write_text(json.dumps({k: v for k, v in tc.items() if k >= today}))
            log('TALK engine', 'made the video' if talked else 'failed; using the old render')
        # SPLIT (owner 2026-12-12, after TALK was too slow 3 times): moving clips for the action shots only; talking shots keep matched mouths.
        if not talked and os.environ.get('DOODLES_SPLIT', '1') == '1' and os.environ.get('MODAL_TOKEN_ID'):
            moved = run(HERE / 'action_make.py', work).returncode == 0
            log('SPLIT action clips', 'ready' if moved else 'failed')
            if not moved and s.get('place'):   # owner 2026-12-13: an action Short never opens with a still picture
                log('HELD before review:', s['id'], 'no moving opening'); note_held(s['id'], 'no moving opening'); release_used(s['id'], 'held: no moving opening'); continue
        if not talked and run(HERE / 'ls_cloud.py', work).returncode:
            if os.environ.get('DOODLES_ALLOW_FASTLIP', '0') != '1':   # owner 2026-12-13: the fast mouths left purple smudges; hold instead
                log('HELD before review:', s['id'], 'cloud lip-sync not done'); note_held(s['id'], 'lip-sync GPU busy'); release_used(s['id'], 'held: lip-sync GPU busy'); continue
            log('cloud lip-sync incomplete; render falls back to fast mouths'); os.environ['FASTLIP'] = '1'
        def render_once(safe):
            if (work / 'short.mp4').is_file():   # keep the first render and its eye report for diagnosis (2026-12-08)
                (work / 'short.mp4').replace(work / 'short-first.mp4')
                if (work / 'eye-audit.json').is_file(): (work / 'eye-audit.json').replace(work / 'eye-audit-first.json')
            return run(HERE / 'render.py', work, env={**os.environ, 'DOODLES_SAFE_EYES': '1' if safe else '0'}).returncode == 0 and (work / 'short.mp4').is_file()
        import eye_audit
        hold = None if talked else eye_audit.gate(work, render_once, log)   # the talk clip already passed the mouth match check
        if hold:   # never reaches the review app; the story goes back and gets new pictures (3 tries, see release_used)
            log('HELD before review:', s['id'], hold); note_held(s['id'], hold); release_used(s['id'], 'render failed' if hold == 'render failed' else 'held: eyes or mouths'); continue
        try:
            import series; title = series.title(s['id'], s['title'], 'short')
        except Exception:
            title = s['title']
        post = f"{title}\n\n{s['caption']}\n\n{TAGS}\n"
        z = OUT / f"doodles-{s['id']}.zip"
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as f:
            f.write(work / 'short.mp4', 'final.mp4'); f.writestr('POST_THIS.txt', post)
            f.write(work / 'dialogue-quality.json','DIALOGUE-QUALITY.json')
            if (work / 'eye-audit.json').is_file(): f.write(work / 'eye-audit.json', 'EYE-AUDIT.json')
            if os.environ.get('DOODLES_PERFORMANCE')=='1':f.write(work/'performance-report.json','PERFORMANCE.json')
            if (work / 'bed.music.json').is_file(): f.write(work / 'bed.music.json', 'MUSIC.json')
            if (work / 'talk-report.json').is_file(): f.write(work / 'talk-report.json', 'TALK.json')
        try:
            mf = jl(str(work / 'mouth_flags.json'), [])
            if mf:
                ff = ROOT / 'data/doodles/mouth_flags.json'; cur = jl(str(ff), {}) if ff.is_file() else {}; cur['doodles-' + s['id']] = mf; ff.write_text(json.dumps(cur, indent=1))
        except Exception as ex: log('mouth flags not saved', ex)
        used = jl(USED, []); used.append(s['id']); USED.write_text(json.dumps(used))
        made.append(s['id']); log('DONE', s['id'], round(time.time() - t), 's')
        for junk in ('k1_in', 'k1_kernel', 'k1_dl', 'ls_in', 'ls_kernel', 'ls_dl', 'silent.mp4'):
            p = work / junk; shutil.rmtree(p, ignore_errors=True) if p.is_dir() else (p.unlink() if p.exists() else None)
    k = jl(KSTAT, {})
    if str(k.get('at', '')) >= RUN_START:   # this run reached Kaggle: record how many Shorts it made (retry_needed reads it)
        k['made'] = len(made); KSTAT.write_text(json.dumps(k))
    (OUT / 'made.txt').write_text('\n'.join(made)); log('made', made)
    if n>0 and not made:raise SystemExit('No compliant Doodles shorts were produced; inspect retained dialogue and service diagnostics')
if __name__ == '__main__': main()
