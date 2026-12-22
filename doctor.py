"""Self-healing doctor. Runs every 3h in GitHub Actions (free, no laptop).
Finds a workflow whose latest run failed, reads the log, then:
  1. playbook  - known harmless causes (quota, network) -> just wait, say so
  2. rollback  - a code commit made since the last good run AND named in the error log is reverted
  3. ai patch  - free LLM proposes a tiny exact-string fix (root .py only, <=25 lines, must compile)
Every change is verified: the workflow is re-run; if it still fails the change is undone and an
ALERT issue explains what was tried. Max 2 attempts per failure. Kill switch: publish/doctor.json {"on":false}.
Never edits .github/, never touches data/ or secrets.
2026-12-21 (owner: the systems must fix themselves when Claude is not there): the patch and the roll back now reach code
anywhere in the repo (systems/**, tools/**, root), except the files in PROTECTED (keys, privacy, posting limits, the
guards); a change to a lane's code must pass that lane's own tests before it is pushed, then the real re-run verifies it.
care.py (inside kick-clock, every 20 min) re-runs a failure once and starts this doctor right after a second failure.
A run a bot started by hand (kick, care) counts as automatic; only a PERSON's hand-started run is report-only."""
import json, os, re, subprocess, sys, time, py_compile
from pathlib import Path
from datetime import datetime, timezone

REPO = os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')
STATE = Path('publish/doctor.json')
SKIP = {'watchdog', 'doctor', 'selfcheck', 'pages build and deployment', 'mindlore-live-redo', 'mindlore-fix1', 'mindlore-bump', 'mindlore-purge-old', 'livedemo-test', 'wordcaps-test', 'braintest',
        # Content Engine and test jobs: they fix themselves next run; the doctor must never patch the channels' code because of them (2026-11-13)
        'scene-factory', 'how-it-ticks-factory', 'scene-test', 'scene-dam-test', 'scene-stitch-test', 'story-art-test', 'story-art-cmp', 'story-art-cmp2', 'story-fast-test', 'blender-test', 'blender-probe', 'ntfy-test'}   # one-off / test workflows never need healing
MAX_ATTEMPTS = 2
# 2026-12-21: never changed automatically: keys, privacy, posting limits and the guards that keep repeats and bad videos out
PROTECTED = re.compile(r'(^\.github/|^data/|^publish/|keys\.json$|privacy|PRIVACY|upload_cap|repeat_guard|variety_guard|voice_gate|trust|rules\.ya?ml$|secret|scanner)', re.I)
PLAYBOOK = [  # (regex, why) -> nothing to change in code; it heals itself
    (r'quotaExceeded|exceeded your (daily )?quota|rate.?limit|429', 'API quota/rate limit: resets by itself'),
    (r'Temporary failure in name resolution|Connection (reset|timed out)|502 Bad Gateway|503 Service', 'Network blip: next run retries'),
    # 2026-12-22: a runner's apt install stalled twice in one night; every install step now ends with these words when all its tries fail
    (r'APT INSTALL FAILED|E: Failed to fetch|E: Unable to locate package|Could not get lock /var/lib/(dpkg|apt)', 'Runner package install failed or stalled: not our code, next run retries'),
]

def sh(*a, check=False):
    r = subprocess.run(a, capture_output=True, text=True)
    if check and r.returncode: raise RuntimeError(' '.join(a) + ': ' + (r.stderr or r.stdout)[-400:])
    return r.stdout.strip() if r.returncode == 0 else ''

def api(path, *extra):
    out = sh('gh', 'api', '-H', 'Accept: application/vnd.github+json', *extra, 'repos/%s/%s' % (REPO, path))
    try: return json.loads(out) if out else {}
    except ValueError: return {}

def load():
    try: s = json.loads(STATE.read_text())
    except (OSError, ValueError): s = {}
    s.setdefault('on', True); s.setdefault('attempts', {}); s.setdefault('pending', []); s.setdefault('log', [])
    return s

def save(s):
    s['log'] = s['log'][-60:]; s['at'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    STATE.write_text(json.dumps(s, indent=1))

def note(s, msg):
    print('DOCTOR:', msg, flush=True); s['log'].append({'t': datetime.now(timezone.utc).strftime('%m-%d %H:%MZ'), 'msg': msg})

def issue(title, body, close=False, count=None):
    """ONE open card per workflow. 2026-12-20: a failure that repeats adds a comment and the title carries the count
    ("Doctor: x (failed 3 times)") instead of the owner having to read several cards for one problem."""
    n = sh('gh', 'issue', 'list', '--state', 'open', '--search', title + ' in:title', '--json', 'number', '-q', '.[0].number')
    full = title + (' (failed %d times)' % count if count and count > 1 else '')
    if close:
        if n: sh('gh', 'issue', 'close', n, '--comment', body)
    elif n:
        sh('gh', 'issue', 'comment', n, '--body', body)
        if count and count > 1: sh('gh', 'issue', 'edit', n, '--title', full)
    else: sh('gh', 'issue', 'create', '--title', full, '--body', body)

def latest_runs():
    runs = api('actions/runs?per_page=100&branch=master').get('workflow_runs', [])
    by = {}
    for r in runs:
        if r['status'] != 'completed' or r['name'] in SKIP: continue
        by.setdefault(r['name'], []).append(r)
    return by

def failed_log(run_id):
    return sh('gh', 'run', 'view', str(run_id), '-R', REPO, '--log-failed')[-9000:]

def suspects(last_ok_sha, bad_sha, log):
    """Code commits between last good run and the failed run whose files are named in the log."""
    if not last_ok_sha or last_ok_sha == bad_sha: return []
    cmp = api('compare/%s...%s' % (last_ok_sha, bad_sha)).get('commits', [])
    out = []
    for c in reversed(cmp):  # newest first
        files = [f['filename'] for f in api('commits/' + c['sha']).get('files', [])]
        code = [f for f in files if f.endswith('.py') and not PROTECTED.search(f)]
        if not code or any(PROTECTED.search(f) for f in files): continue
        if any(f in log or os.path.basename(f) in log for f in code): out.append((c['sha'], c['commit']['message'].splitlines()[0], code))
    return out

def compiles():
    return all(not _bad(p) for p in list(Path('.').glob('*.py')) + list(Path('systems').rglob('*.py')) + list(Path('tools').glob('*.py')))


def lane_tests_pass(files):
    """2026-12-21: a change under systems/<lane>/ must pass that lane's own tests before it is pushed."""
    lanes = {f.split('/')[1] for f in files if f.startswith('systems/') and f.count('/') >= 2}
    for lane in lanes:
        d = Path('systems') / lane / 'tests'
        if not d.is_dir(): continue
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pytest', 'pyyaml', 'numpy', 'pillow'], capture_output=True)
        r = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-x', str(d)], capture_output=True, text=True)
        print('lane tests', lane, 'passed' if r.returncode == 0 else 'FAILED', (r.stdout or '')[-300:], flush=True)
        if r.returncode != 0: return False
    return True
def _bad(p):
    try: py_compile.compile(str(p), doraise=True); return False
    except Exception: return True

def push(msg):
    sh('git', 'config', 'user.name', 'doctor-bot'); sh('git', 'config', 'user.email', 'bot@users.noreply.github.com')
    sh('git', 'add', '-A', '--', '*.py', 'systems', 'tools', 'publish/doctor.json')
    if sh('git', 'status', '--porcelain'):
        sh('git', 'commit', '-qm', msg)
    elif sh('git', 'rev-parse', 'HEAD') == sh('git', 'rev-parse', '@{u}'):
        return None   # nothing to push; (a clean tree with an unpushed `git revert` commit IS pushed: found by drill round 2)
    for _ in range(3):
        if subprocess.run(['git', 'push', '-q'], capture_output=True).returncode == 0: break
        sh('git', 'pull', '-q', '--rebase')
    return sh('git', 'rev-parse', 'HEAD')

def rerun(wf_id):
    subprocess.run(['gh', 'workflow', 'run', str(wf_id), '-R', REPO, '--ref', 'master'], capture_output=True)

def ai_patch(log):
    """Ask the free LLM for one exact replacement. Returns (file, old, new, why) or None."""
    try:
        import llm
        if not llm.available(): return None
        files = []
        for path, ln0 in dict.fromkeys(re.findall(r'File "([^"]+\.py)", line (\d+)', log)):
            rel = path.split('/shelfmade-dashboard/shelfmade-dashboard/')[-1] if '/shelfmade-dashboard/shelfmade-dashboard/' in path else path
            if Path(rel).is_file() and not PROTECTED.search(rel) and not rel.startswith('/'): files.append((rel, ln0))
        if not files: return None
        name, ln = files[-1]; ln = int(ln); src = Path(name).read_text().splitlines()
        ctx = '\n'.join('%d: %s' % (i + 1, src[i]) for i in range(max(0, ln - 25), min(len(src), ln + 25)))
        r = llm.json_call('You are a careful Python maintainer. Reply JSON only.',
            'A CI job failed. Error log tail:\n%s\n\nCode of %s around line %d:\n%s\n\nPropose the smallest safe fix as JSON '
            '{"old":"exact text copied from the code, must appear once","new":"replacement","why":"one sentence"}. '
            'If it is not a code bug (network, quota, data) reply {"old":""}.' % (log[-3500:], name, ln, ctx), temperature=0.1)
        if not r or not r.get('old') or r['old'] == r.get('new'): return None
        return name, r['old'], r.get('new', ''), r.get('why', '')
    except Exception as e:
        print('ai_patch error', e); return None

def main():
    s = load()
    sh('git', 'config', 'user.name', 'doctor-bot'); sh('git', 'config', 'user.email', 'bot@users.noreply.github.com')   # BUG found by the drill: revert failed without an identity, so rollback never ran
    if not s['on']: print('doctor off'); return
    by = latest_runs(); wfs = {w['name']: w['id'] for w in api('actions/workflows?per_page=100').get('workflows', [])}
    now = time.time(); changed = False
    # 1) verify earlier fixes
    keep = []
    for p in s['pending']:
        runs = [r for r in by.get(p['wf'], []) if r['created_at'] > p['at']]
        if not runs and now - p['ts'] < 7200: keep.append(p); continue
        if runs and runs[0]['conclusion'] == 'success':
            note(s, 'VERIFIED fix for %s (%s)' % (p['wf'], p['what'])); s['attempts'].pop(p['wf'], None)
            issue('Doctor: ' + p['wf'], 'Fixed and verified: %s.' % p['what'], close=True); changed = True
        else:
            note(s, 'FIX FAILED for %s, undoing (%s)' % (p['wf'], p['what']))
            sh('git', 'pull', '-q', '--rebase'); sh('git', 'revert', '--no-edit', p['commit'])
            push('doctor: undo unhelpful fix %s' % p['commit'][:7])
            issue('Doctor: ' + p['wf'], 'I tried: %s. It did not fix the failure, so I undid it. Needs a human (or the next attempt). Log tail:\n```\n%s\n```' % (p['what'], p.get('log', '')[-1500:])); changed = True
    s['pending'] = keep
    # 2) diagnose failing workflows
    for name, runs in by.items():
        last = runs[0]
        if last['conclusion'] == 'success':
            if name in s['attempts']: s['attempts'].pop(name); s.get('fails', {}).pop(name, None); issue('Doctor: ' + name, 'Healthy again.', close=True); changed = True
            continue
        if last['conclusion'] not in ('failure', 'timed_out') or any(p['wf'] == name for p in s['pending']): continue
        if now - datetime.fromisoformat(last['updated_at'].replace('Z', '+00:00')).timestamp() > 86400: continue
        if s.setdefault('seen', {}).get(name) != last['id']:   # count each failed run once
            s['seen'][name] = last['id']; s.setdefault('fails', {})[name] = s.get('fails', {}).get(name, 0) + 1
        if s['attempts'].get(name, 0) >= MAX_ATTEMPTS: continue
        log = failed_log(last['id'])
        # 2026-12-20: a hand-started run (workflow_dispatch) is usually a helper's TEST with its own inputs (doctor #713 was a
        # voice re-do in progress, #714 a test-script input). Rolling back or AI-patching code because of it would fight
        # the person or helper running it. Report only: one card, with the count, no code change.
        if last.get('event') == 'workflow_dispatch' and not ((last.get('triggering_actor') or {}).get('login') or '').endswith('[bot]'):
            s['attempts'][name] = s['attempts'].get(name, 0) + 1
            note(s, '%s: hand-started run failed; reported, no code change' % name)
            issue('Doctor: ' + name, 'Hand-started run failed: %s. Not changed automatically (it may be a test). Log tail:\n```\n%s\n```' % (last['html_url'], log[-1500:]), count=s['fails'][name]); changed = True; continue
        why = next((w for rx, w in PLAYBOOK if re.search(rx, log, re.I)), None)
        if why: note(s, '%s: %s (no change needed)' % (name, why)); changed = True; continue
        s['attempts'][name] = s['attempts'].get(name, 0) + 1
        ok_sha = next((r['head_sha'] for r in runs if r['conclusion'] == 'success'), None)
        what = None; sha = None
        sus = suspects(ok_sha, last['head_sha'], log)
        if sus and not any(c['sha'] == sus[0][0] for c in s.get('undone', [])):
            c, msg, files = sus[0]
            head0 = sh('git', 'rev-parse', 'HEAD')
            if subprocess.run(['git', 'revert', '--no-edit', c], capture_output=True).returncode == 0 and compiles() and lane_tests_pass(files):
                what = 'rolled back %s "%s" (%s)' % (c[:7], msg, ', '.join(files)); s.setdefault('undone', []).append({'sha': c})
            else:
                sh('git', 'revert', '--abort'); sh('git', 'reset', '-q', '--hard', head0)   # 2026-12-21: a finished revert that fails the tests is dropped too
        if not what:
            p = ai_patch(log)
            if p:
                f, old, new, w = p; t = Path(f).read_text()
                if t.count(old) == 1 and abs(len(new.splitlines()) - len(old.splitlines())) <= 25 and len(old.splitlines()) <= 25:
                    Path(f).write_text(t.replace(old, new, 1))
                    if _bad(Path(f)) or not lane_tests_pass([f]): Path(f).write_text(t)
                    else: what = 'AI patch in %s: %s' % (f, w)
        if what:
            t0 = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')   # taken BEFORE the re-run starts so that run is counted when verifying
            sha = push('doctor: ' + what[:100])
            if sha:
                rerun(wfs.get(name, last['workflow_id']))
                s['pending'].append({'wf': name, 'commit': sha, 'what': what, 'at': t0, 'ts': now, 'log': log[-1500:]})
                note(s, '%s: %s -> re-run started' % (name, what)); issue('Doctor: ' + name, 'Failure found. I did: %s. Re-run started; I will verify it.' % what); changed = True; continue
        note(s, '%s: no safe automatic fix found' % name)
        issue('Doctor: ' + name, 'Failed run %s. No safe automatic fix found (attempt %d/%d). Log tail:\n```\n%s\n```' % (last['html_url'], s['attempts'][name], MAX_ATTEMPTS, log[-2000:]), count=s.get('fails', {}).get(name)); changed = True
    save(s)
    sh('git', 'add', 'publish/doctor.json'); push('doctor: state') if sh('git', 'status', '--porcelain') else None

if __name__ == '__main__':
    main()
