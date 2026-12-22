#!/usr/bin/env python3
"""ONE command for the whole test suite, the same everywhere:   python3 tools/test_all.py

Why this exists (2026-12-21, about 10:20 PM CT). Two helpers ran "the full suite" that evening and counted 32 and 123
failing tests. Neither number was the truth, and nobody could say which tests were really red:
  - `python -m unittest discover -s tests` gave 32 (7 failures + 25 errors).
  - one `pytest tests systems` process gave 123 to 138: the systems each have modules with the same names (status,
    rules, plan ...), so in ONE process the second system imports the first system's module and its tests fail. Each
    system's tests pass when run alone, which is how CI has always run them.
  - plain `pytest .` stops at collection: two files are both called test_demand_radar.py, and helper scripts such as
    doodles_engine/ls_test.py are not tests.
CI ran only 12 of the 98 files in tests/ and none of systems/shared, so most of the suite had no referee at all.

What it does:
  1. Runs every test group in ITS OWN process: each file of tests/ alone, and each systems folder alone. Nothing leaks
     from one group to the next, so the order never matters.
  2. Runs offline. Any network call outside this machine fails at once (tools/_offline_plugin.py), so the result does
     not depend on the network, here or in CI.
  3. Fails if a test changes a file that is tracked by git (on 2026-12-21 two tests were found using up real posting
     slots in posting-slots-used.json).
  4. Compares the red tests with tests/KNOWN-RED.json, the written list of tests that are red for a known reason.
     NEW red test                  -> exit 1.
     A listed test that now passes -> exit 1 too ("take it off the list"), so the list can never go stale.
     Entries marked "env": true may pass or fail (they need a font, Node or the Mac's own files).
  5. Writes the result to data/health/tests.json when asked (--write); the status page reads that file.

Never delete a test to get this green and never loosen a gate. Fix the code, fix the test, or park the test under
tests/parked/ with the reason; a red test that must wait goes in KNOWN-RED.json with its class and its reason.
"""
import argparse, datetime, json, os, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / 'tests' / 'KNOWN-RED.json'
OUT = ROOT / 'data' / 'health' / 'tests.json'
# Folders whose tests run together in one process (they share one system's modules). tests/ runs file by file.
FOLDERS = ['systems/shared', 'systems/shelfmade/tests', 'systems/mindlore/tests', 'systems/doodles/tests',
           'systems/howitticks/tests', 'systems/_factory/tests', 'systems/_parked/demo/tests']
# test_*.py files that are deliberately outside the run. Anything else that is not covered is reported as a gap.
NOT_TESTS = {'tests/parked'}


def groups():
    g = [('tests/' + p.name, [str(p.relative_to(ROOT))]) for p in sorted((ROOT / 'tests').glob('test_*.py'))]
    g += [(f, [f]) for f in FOLDERS if (ROOT / f).is_dir()]
    return g


def uncovered():
    """test_*.py files no group runs: a gap, reported loudly."""
    covered = [ROOT / 'tests'] + [ROOT / f for f in FOLDERS]
    out = []
    for p in ROOT.rglob('test_*.py'):
        rel = p.relative_to(ROOT).as_posix()
        if any(part in ('.git', 'node_modules', '__pycache__') for part in p.parts): continue
        if any(rel.startswith(n + '/') for n in NOT_TESTS): continue
        if p.parent in covered or rel == 'tools/test_all.py': continue
        out.append(rel)
    return sorted(out)


def tracked_changes():
    r = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], capture_output=True, text=True)
    return {l[3:] for l in r.stdout.splitlines() if l.strip() and '__pycache__' not in l}


def run_group(name, paths, timeout):
    """-> (results {test id: 'pass'|'fail'|'skip'}, note). A crash or a collection error is one failed id for the group."""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / 'tools')]), PYTHONDONTWRITEBYTECODE='1',
               STUDIO_TESTS_OFFLINE='1', TZ='UTC')
    for k in list(env):   # no real key may ever reach a test
        if any(s in k.upper() for s in ('TOKEN', 'SECRET', 'API_KEY', 'PASSWORD')) and k != 'STUDIO_TESTS_OFFLINE': env.pop(k)
    with tempfile.TemporaryDirectory() as t:
        xml = Path(t) / 'r.xml'
        cmd = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-p', '_offline_plugin', '--junitxml', str(xml), '-o', 'junit_family=xunit1', *paths]
        try:
            r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {name + '::<timeout>': 'fail'}, 'timed out after %d s' % timeout
        res = {}
        if xml.is_file():
            for tc in ET.parse(xml).getroot().iter('testcase'):
                f = tc.get('file') or (tc.get('classname') or '').replace('.', '/') + '.py'
                cls = (tc.get('classname') or '').split('.')[-1]
                tid = '%s::%s::%s' % (f, cls, tc.get('name'))
                if tc.find('failure') is not None or tc.find('error') is not None: res[tid] = 'fail'
                elif tc.find('skipped') is not None: res.setdefault(tid, 'skip')
                else: res.setdefault(tid, 'pass')
        tail = (r.stdout.strip().splitlines() or [''])[-1]
        why = [l[1:].strip()[:200] for l in r.stdout.splitlines() if l.startswith('E  ')]
        tail += ''.join('\n      | ' + w for w in list(dict.fromkeys(why))[:6])   # the first reasons, so a red CI run explains itself
        if r.returncode not in (0, 1, 5) or (r.returncode != 5 and not res):   # 5 = no tests collected
            res[name + '::<did not run>'] = 'fail'
        return res, tail


def compare(results, ledger):
    """-> (new_red, stale, known_red). Pure, so it can be tested."""
    red = sorted(k for k, v in results.items() if v == 'fail')
    new = [k for k in red if k not in ledger]
    known = [k for k in red if k in ledger]
    stale = sorted(k for k, e in ledger.items() if k not in red and not e.get('env'))
    return new, stale, known


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--write', action='store_true', help='save the result to data/health/tests.json')
    ap.add_argument('--only', help='run only groups whose name contains this text')
    ap.add_argument('--timeout', type=int, default=600)
    a = ap.parse_args()
    ledger = json.loads(LEDGER.read_text()).get('tests', {}) if LEDGER.is_file() else {}
    before = tracked_changes(); results, wrote, notes, ran = {}, [], {}, []
    for name, paths in groups():
        if a.only and a.only not in name: continue
        res, tail = run_group(name, paths, a.timeout); ran.append(name)
        results.update(res); notes[name] = tail
        changed = tracked_changes() - before
        if changed:
            wrote.append({'group': name, 'files': sorted(changed)}); before |= changed
        bad = sum(1 for v in res.values() if v == 'fail')
        print('%-52s %s' % (name, ('RED %d  ' % bad if bad else 'ok     ') + tail), flush=True)
    new, stale, known = compare(results, ledger)
    if a.only: stale = [k for k in stale if any(k.startswith(r + '::') or k.startswith(r + '/') for r in ran)]   # judge only what ran
    gap = uncovered()
    ok = not (new or stale or wrote or gap)
    summary = {
        'when_utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'python': '%d.%d' % sys.version_info[:2], 'ok': ok,
        'tests': len(results), 'passed': sum(1 for v in results.values() if v == 'pass'),
        'skipped': sum(1 for v in results.values() if v == 'skip'),
        'known_red': len(known), 'new_red': new, 'stale_list': stale, 'wrote_real_files': wrote, 'not_run': gap,
        'run': os.environ.get('GITHUB_RUN_ID', ''), 'commit': os.environ.get('GITHUB_SHA', '')[:7],
    }
    print('\nTESTS %s: %d run, %d passed, %d skipped, %d known red (listed in tests/KNOWN-RED.json), %d NEW red' % (
        'OK' if ok else 'RED', summary['tests'], summary['passed'], summary['skipped'], len(known), len(new)))
    for k in new: print('  NEW RED   ' + k)
    for k in stale: print('  NOW GREEN, take it off tests/KNOWN-RED.json:  ' + k)
    for w in wrote: print('  A TEST CHANGED A REAL FILE  %s -> %s' % (w['group'], ', '.join(w['files'])))
    for k in gap: print('  NOT RUN BY ANY GROUP (add its folder to FOLDERS)  ' + k)
    if a.write and not a.only:
        # Saved only when the result changed or the saved one is older than 20 hours, so a busy day of pushes does not
        # make a commit per push. The status page shows the saved time and flags a result older than 2 days.
        same = False
        try:
            old = json.loads(OUT.read_text()); stable = lambda d: {k: v for k, v in d.items() if k not in ('when_utc', 'run', 'commit')}
            age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.strptime(old['when_utc'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
            same = stable(old) == stable(summary) and age < datetime.timedelta(hours=20)
        except (OSError, ValueError, KeyError): pass
        if not same:
            OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(summary, indent=1) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
