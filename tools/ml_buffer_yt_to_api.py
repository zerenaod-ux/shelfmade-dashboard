"""MindLore: hand every YouTube post Buffer still holds to the YouTube API path (2027-01-01).

Why: Buffer's free plan stopped publishing to YouTube. New posts were refused on 2026-12-29, and on 2026-12-31 the held post
gh736 (9 PM CT) was dropped at its slot without being published: MindLore had 1 of 2 posts that day (read from the real
channel, data/analytics/mindlore.json). Seven more held posts would fail the same way.

What it does, for each future '<id>-ml-youtube' key in publish/state-mindlore.json "done":
  1. deletes that post in Buffer by its remote id (a booking, not a video: the video file and its approval are untouched);
  2. moves the key from "done" to "moved_to_youtube_api" with the date and the reason (nothing is lost; to undo, move it back).
Then tools/yt_direct.py sees the video as waiting and the 9 PM slot as free, and books it itself.
A post Buffer cannot delete is moved only when Buffer says it no longer exists. Instagram and TikTok posts are not touched.
Run by the workflow ml-buffer-yt-move (BUFFER_TOKEN, PUBLISH_BRAND=mindlore). DRY=1 prints and changes nothing.
"""
import datetime, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import publisher as P  # noqa: E402


def main():
    if not P.TOKEN: sys.exit('no BUFFER_TOKEN')
    dry = os.environ.get('DRY') == '1'
    now = datetime.datetime.now(datetime.timezone.utc)
    state = P.load(P.STATE, {'done': {}}); moved = state.setdefault('moved_to_youtube_api', {}); n = 0
    for k, v in sorted(state['done'].items(), key=lambda kv: str((kv[1] or {}).get('due') if isinstance(kv[1], dict) else '')):
        if not k.endswith('-ml-youtube') or not isinstance(v, dict) or not v.get('due') or not v.get('remote'): continue
        due = datetime.datetime.fromisoformat(v['due'].replace('Z', '+00:00'))
        if due <= now + datetime.timedelta(minutes=20): continue
        if dry: print('WOULD MOVE', k, v['due']); continue
        r = P.api('mutation($i:DeletePostInput!){deletePost(input:$i){__typename ... on MutationError{message}}}', {'i': {'id': v['remote']}})
        out = json.dumps(r)[:240]; gone = 'not found' in out.lower() or 'does not exist' in out.lower()
        if ('MutationError' in out or r.get('errors')) and not gone:
            print('NOT MOVED', k, v['due'], '| Buffer would not delete it:', out); continue
        moved[k] = dict(v, moved_at=now.strftime('%Y-%m-%dT%H:%MZ'), why='Buffer free plan no longer publishes to YouTube (gh736 was dropped unpublished on 2026-12-31); the Buffer booking was removed, tools/yt_direct.py books it')
        state['done'].pop(k); n += 1; print('MOVED', k, v['due'])
    if not dry: P.STATE.write_text(json.dumps(state, indent=1))
    print('MOVED TO THE YOUTUBE API PATH: %d | YouTube posts Buffer still holds in our state: %d' % (
        n, sum(1 for k in state['done'] if k.endswith('-ml-youtube') and str((state['done'][k] or {}).get('due', '')) > now.strftime('%Y-%m-%dT%H:%M'))))


if __name__ == '__main__':
    main()
