"""FALLBACK RE-VOICE (2026-12-20 8:30 PM CT, follow-up to the Andrew gate, commit 7cd9697).

Owner 2026-12-20 1:51 PM CT: ShelfMade is Andrew, "Bella is very not interesting". When Microsoft's voice fails three times a
build still finishes in Bella so posting never stops, but its card is marked "Bella fallback, needs a re-voice in Andrew" and
autopilot never approves it. This job closes that gap by itself:

  1. finds open ShelfMade review cards that carry the fallback mark,
  2. takes the build's own script.json from its release zip (the script after every lab, unchanged),
  3. voices and renders it again in Andrew (wb_build.build, the same path as the daily build),
  4. checks the voice with systems/shared/voice_gate.py (pitch at or under 160 Hz),
  5. parks the old zip on the release as parked-bella-<name>.zip (nothing deleted), uploads the new zip under the old name,
  6. points the card at the new video, removes the fallback line, sets checks-ok, and comments what it did.
Autopilot then approves it on its normal hold. If Andrew fails again, nothing changes and the next run tries again.

  python fallback_revoice.py            act on every marked card (workflow sm-fallback-revoice.yml, every 3 h, kick restarts it)
  DRY=1 python fallback_revoice.py      say what it would do, change nothing
  SIMULATE=<release tag> DRY=1 ...      treat that release as a fallback card: build it in Andrew, gate it, show the card edit
"""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REPO = os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')
MARK = 'Bella fallback, needs a re-voice in Andrew'


def sh(*a, check=True):
    r = subprocess.run(a, capture_output=True, text=True)
    if check and r.returncode: raise RuntimeError('%s: %s' % (' '.join(a[:3]), (r.stderr or r.stdout)[-300:]))
    return r.stdout


def data_of(body):
    m = re.search(r'<!--DATA (.*?) DATA-->', body or '', re.S)
    return json.loads(m.group(1)) if m else {}


def is_fallback(body):
    d = data_of(body)
    return MARK in (body or '') and d.get('brand', 'shelfmade') == 'shelfmade' and bool(d.get('tag'))


def fix_body(body, new_url):
    """Point the card at the Andrew video and drop the fallback line. Everything else stays as it was."""
    d = data_of(body); old = d.get('url') or ''
    lines = [l for l in body.split('\n') if MARK not in l]
    out = '\n'.join(lines)
    if old: out = out.replace(old, new_url)
    d['url'] = new_url; d['revoiced'] = 'Andrew, by sm-fallback-revoice'
    return re.sub(r'<!--DATA .*? DATA-->', lambda _m: '<!--DATA %s DATA-->' % json.dumps(d), out, flags=re.S)


def cards():
    if os.environ.get('SIMULATE'):
        tag = os.environ['SIMULATE']
        body = ('**Video:** https://example.invalid/old.mp4\n```\nNO  %s (simulated)\n```\n<!--DATA %s DATA-->'
                % (MARK, json.dumps({'tag': tag, 'brand': 'shelfmade', 'url': 'https://example.invalid/old.mp4', 'title': 'simulated'})))
        return [{'number': 0, 'body': body, 'labels': [{'name': 'checks-warn'}]}]
    out = sh('gh', 'issue', 'list', '--repo', REPO, '--label', 'review', '--state', 'open', '--limit', '100', '--json', 'number,body,labels')
    return [c for c in json.loads(out or '[]') if is_fallback(c.get('body'))]


def revoice(card, dry):
    d = data_of(card['body']); tag = d['tag']
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        sh('gh', 'release', 'download', tag, '--repo', REPO, '-D', str(t / 'z'), '-p', 'sm-wb-*.zip')
        z = sorted((t / 'z').glob('sm-wb-*.zip'))[0]
        with zipfile.ZipFile(z) as f:
            if 'script.json' not in f.namelist():
                print('FALLBACK REVOICE #%s %s: no script.json in %s (built before 2026-12-20); left for the owner' % (card['number'], tag, z.name)); return False
            script = json.loads(f.read('script.json'))
        os.environ['WB_VOICE_ENGINE'] = 'edge'
        sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
        import wb_build
        out = t / 'wb'
        mp4 = wb_build.build(script, out, kind='short')
        if (out / 'VOICE_FALLBACK.txt').exists():
            print('FALLBACK REVOICE #%s %s: Andrew failed again; card unchanged, next run tries again' % (card['number'], tag)); return False
        sys.path.insert(0, str(ROOT / 'systems' / 'shared')); import voice_gate
        problem = voice_gate.check_file(mp4)
        if problem:
            print('FALLBACK REVOICE #%s %s: refused by the voice gate: %s' % (card['number'], tag, problem)); return False
        name = z.stem[len('sm-wb-'):]
        if dry:
            print('FALLBACK REVOICE DRY #%s %s: Andrew build OK (%s); would park %s as parked-bella-%s, upload the new zip, point the card at it, set checks-ok'
                  % (card['number'], tag, mp4.name, z.name, z.name))
            print('--- card body after the edit ---\n' + fix_body(card['body'], 'https://new.video/after-upload.mp4')[:900]); return True
        shutil.rmtree(ROOT / 'out', ignore_errors=True)
        sh(sys.executable, 'wb_pack.py', str(out), 'short', name)
        new_zip = ROOT / 'out' / z.name
        parked = t / ('parked-bella-' + z.name); shutil.copy(z, parked)
        sh('gh', 'release', 'upload', tag, str(parked), '--repo', REPO, '--clobber')
        sh('gh', 'release', 'upload', tag, str(new_zip), '--repo', REPO, '--clobber')
        import review_publish
        url = review_publish.cloud_upload(mp4, 'shelfmade')
        (t / 'body.md').write_text(fix_body(card['body'], url))
        n = str(card['number'])
        sh('gh', 'issue', 'edit', n, '--repo', REPO, '--body-file', str(t / 'body.md'), '--add-label', 'checks-ok', '--remove-label', 'checks-warn')
        sh('gh', 'issue', 'comment', n, '--repo', REPO, '--body',
           'Re-voiced in Andrew by sm-fallback-revoice from this build\'s own script (voice gate passed). The Bella file is parked on the release as %s. Autopilot approves it on its normal hold.' % parked.name)
        print('FALLBACK REVOICE #%s %s: done, card now %s' % (n, tag, url)); return True


def main():
    try:
        if re.search(r'^fallback_revoice:\s*off', (ROOT / 'systems' / 'shelfmade' / 'rules.yml').read_text(), re.M):
            print('FALLBACK REVOICE: off in systems/shelfmade/rules.yml'); return
    except OSError: pass
    dry = os.environ.get('DRY') == '1' or bool(os.environ.get('SIMULATE'))
    cs = cards()
    print('FALLBACK REVOICE: %d marked card(s)%s' % (len(cs), ' (dry run)' if dry else ''))
    done = 0
    for c in cs:
        try:
            done += bool(revoice(c, dry))
        except SystemExit as e:
            print('FALLBACK REVOICE #%s: build stopped: %s; next run tries again' % (c['number'], e))
        except Exception as e:
            print('FALLBACK REVOICE #%s: %s; next run tries again' % (c['number'], str(e)[:200]))
    print('FALLBACK REVOICE: %d re-voiced' % done)


if __name__ == '__main__':
    main()
