"""Geary Town review path (2026-12-15): put a finished kids episode in the existing review app, marked Kids.
1. A review-only prerelease in shelfmade-dashboard named ce-YYYYMMDD-HHMM-geary<episode> holding <tag>.mp4 and the Shorts
   (the review app plays release videos whose tag and file name match).
2. A videos.json entry in content-engine with "channel": "geary-town" (How It Ticks publishing skips these: ce_publisher.is_kids).
3. A review card (issue) in content-engine with labels scene-review + kids (+ checks-ok or checks-warn). The autopilot never
   approves kids cards; Approve only files the video under Saved. Nothing is posted (kids publishing is OFF, kids_engine/publish.py).
Usage: python -m kids_engine.review EPISODE_ID EPISODE.mp4 TIMELINE.json CHECK.json CONTENT_ENGINE_DIR [SHORT.mp4 ...]"""
import datetime, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

DASH, CE = 'zerenaod-ux/shelfmade-dashboard', 'zerenaod-ux/content-engine'


def make_tag(ep_id, now=None):
    now = now or datetime.datetime.now(ZoneInfo('America/Chicago'))
    return 'ce-%s-geary%s' % (now.strftime('%Y%m%d-%H%M'), ''.join(c for c in ep_id.lower() if c.isalnum()))


def card_body(title, url, tag, ok):
    return ('Geary Town kids episode (kids channel draft, NOT posted). 3D (Blender), made free on GitHub CPU.\n\n'
            'Watch: %s\n\nSaved in the Geary Town review list: %s. Approve files it under Saved, Skip holds it under Delete. '
            'Nothing is posted: Geary Town publishing stays off until its own channel and Buffer connection exist.\n\n'
            'Checks: %s\n' % (url, tag, 'ok' if ok else 'see check.json in the release'))


def sh(*a, **k): return subprocess.run(a, check=True, text=True, **k)


def main(ep_id, mp4, timeline, check, ce_dir, *shorts):
    tl = json.loads(Path(timeline).read_text()); ok = json.loads(Path(check).read_text()).get('ok', False)
    tag = make_tag(ep_id); d = Path(tempfile.mkdtemp()); main_mp4 = d / (tag + '.mp4'); shutil.copy(mp4, main_mp4)
    sh('gh', 'release', 'create', tag, str(main_mp4), *shorts, check, '-R', DASH, '--prerelease', '--title', 'Geary Town review ' + tag,
       '--notes', 'Kids channel draft for owner review only. Not posted.')
    url = 'https://github.com/%s/releases/download/%s/%s.mp4' % (DASH, tag, tag)
    vj = Path(ce_dir) / 'data' / 'scenes' / 'videos.json'; v = json.loads(vj.read_text())
    v.append({'date': tag[3:7] + '-' + tag[7:9] + '-' + tag[9:11], 'tag': tag, 'title': tl['title'], 'video': url,
              'topic': 'Geary Town kids episode: ' + (tl.get('badge') or ''), 'topic_key': 'geary-' + ep_id, 'channel': 'geary-town',
              'generation_origin': 'claude-3d-blender', 'production_evidence': None})
    vj.write_text(json.dumps(v, indent=1, ensure_ascii=False) + '\n')
    sh('git', '-C', ce_dir, 'add', '--', 'data/scenes/videos.json'); sh('git', '-C', ce_dir, 'commit', '-q', '-m', 'Geary Town review entry ' + tag)
    sh('git', '-C', ce_dir, 'push', '-q', 'origin', 'HEAD:main')
    subprocess.run(['gh', 'api', 'repos/%s/labels' % CE, '-f', 'name=kids', '-f', 'color=ff8a1f', '-f', 'description=Geary Town kids channel'],
                   capture_output=True)   # already there is fine
    sh('gh', 'api', 'repos/%s/issues' % CE, '-f', 'title=Geary Town: ' + tl['title'], '-f', 'body=' + card_body(tl['title'], url, tag, ok),
       '-f', 'labels[]=scene-review', '-f', 'labels[]=kids', '-f', 'labels[]=' + ('checks-ok' if ok else 'checks-warn'), stdout=subprocess.DEVNULL)
    print('REVIEW', tag, url)


if __name__ == '__main__':
    main(*sys.argv[1:])
