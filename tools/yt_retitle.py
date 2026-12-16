"""How It Ticks: change titles of videos already on YouTube (owner 2026-12-15, curiosity titles, docs/HT3D.md "Title rule").
For every video in data/howitticks/yt-api-state.json whose title differs from content-engine's review index (checkout in ./ce),
it sets the new title and the new first line of the description (videos.update, snippet only; schedule and privacy untouched).
Needs the How It Ticks key WITH the full 'youtube' scope (tools/howitticks_youtube_key.py since 2026-12-15). An old
upload-only key gets 403 insufficient scopes: the run says so and changes nothing. Runs hourly; does nothing when all match."""
import json, sys
from pathlib import Path
sys.path.insert(0, 'tools')
import yt_ht as Y

idx = json.loads(Path('ce/data/scenes/review/index.json').read_text())
want = {i['tag']: i.get('title') for i in idx['items']}
state = json.loads(Y.STATE.read_text())
sys.path.insert(0, 'ce'); import ce_publisher as P
fix = lambda t: t if P.title_ok(t) else P.repair_title(t)
todo = [(t, v) for t, v in state['done'].items() if v.get('video') and v.get('title') and want.get(t) and fix(want[t]) != fix(v['title'])]
if not todo: print('all YouTube titles match'); raise SystemExit(0)
a = Y.token(); H = {'Authorization': 'Bearer ' + a}
done = 0
for tag, v in todo:
    title = fix(want[tag])
    if not P.title_ok(title): print('SKIP, title breaks rule:', tag, title); continue
    with Y.http('https://www.googleapis.com/youtube/v3/videos?part=snippet&id=' + v['video'], headers=H) as r: items = json.load(r).get('items', [])
    if not items: print('not found on YouTube:', tag, v['video']); continue
    sn = items[0]['snippet']; old = sn.get('title', '')
    desc = sn.get('description', '')
    desc = title + desc[len(old):] if desc.startswith(old) else title + Y.DESC
    body = {'id': v['video'], 'snippet': {'title': title[:100], 'description': desc, 'categoryId': sn.get('categoryId', '27'),
            **({'tags': sn['tags']} if sn.get('tags') else {}), **({'defaultLanguage': sn['defaultLanguage']} if sn.get('defaultLanguage') else {})}}
    try:
        with Y.http('https://www.googleapis.com/youtube/v3/videos?part=snippet', json.dumps(body).encode(),
                    {**H, 'Content-Type': 'application/json'}, method='PUT') as r: json.load(r)
    except RuntimeError as e:
        if '403' in str(e) and 'scope' in str(e).lower():
            print('The How It Ticks key can only upload, not edit. Owner: re-run tools/howitticks_youtube_key.py (now asks for edit'
                  ' rights) and save it again as YT_REFRESH_TOKEN_HOWITTICKS. Nothing changed.'); break
        print('FAILED', tag, str(e)[:200]); continue
    v['old_title'] = v.get('title'); v['title'] = title; done += 1
    print('re-titled', tag, v['video'], ':', old, '->', title)
Y.STATE.write_text(json.dumps(state, indent=1))
print(done, 'of', len(todo), 're-titled')
