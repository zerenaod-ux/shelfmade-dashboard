"""Buffer side of a retitle (2026-12-20 10:50 PM CT, owner rule: titles must be right everywhere, not only on YouTube).

Why: on Dec 20 gh723 and gh707 were retitled on YouTube only. Their Instagram and TikTok entries kept the broken
title ("Why The Sunset Photo Ruined"), so Buffer would have posted it. tools/yt_direct.py retitle() now calls this
after YouTube confirms the new title.

What it does, for one tag (e.g. gh723-dd) and its new title:
  1. publish/approved-<brand>.json: every platform entry of that tag gets the new title, and the caption's first line
     (the title line) becomes the new title. Future Buffer bookings use it.
  2. Posts already handed to Buffer (publish/state-<brand>.json, key <tag>-instagram / <tag>-tiktok) that have not gone
     out: a new post is created at the SAME time with the new text, read back, and only then the old one is deleted.
     A post that was already sent is left alone and reported.
Needs BUFFER_TOKEN. Without it, step 1 still runs and step 2 is reported as skipped.
"""
import json, os
from pathlib import Path

B = Path(__file__).resolve().parents[2]


def _first_line(text, new):
    lines = (text or '').split('\n')
    if lines: lines[0] = new
    return '\n'.join(lines)


def retitle_social(brand, tag, new):
    suf = '' if brand == 'shelfmade' else '-' + brand
    ap = B / 'publish' / ('approved%s.json' % suf)
    changed = []
    if ap.exists():
        a = json.loads(ap.read_text())
        for it in a.get('items', []):
            if it.get('id', '').startswith(tag + '-') and it.get('title') != new:
                it['title_before'] = it.get('title'); it['title'] = new
                if it.get('platform') in ('instagram', 'tiktok'): it['text'] = _first_line(it.get('text'), new)
                changed.append(it['id'])
        if changed: ap.write_text(json.dumps(a, indent=1, ensure_ascii=False) + '\n')
    print('BUFFER RETITLE %s approved entries changed: %s' % (tag, ', '.join(changed) or 'none (already right)'))
    if not os.environ.get('BUFFER_TOKEN', '').strip():
        print('BUFFER RETITLE %s: no BUFFER_TOKEN in this job, posts already in Buffer were not checked' % tag); return
    os.environ['PUBLISH_BRAND'] = brand
    import sys; sys.path.insert(0, str(B))
    import publisher as P
    st = json.loads(P.STATE.read_text()) if P.STATE.exists() else {'done': {}}
    items = {i['id']: i for i in json.loads(ap.read_text()).get('items', [])} if ap.exists() else {}
    q = 'query($i:PostInput!){post(input:$i){id status dueAt text}}'
    for plat in ('instagram', 'tiktok'):
        key = '%s-%s' % (tag, plat); rec = st.get('done', {}).get(key); item = items.get(key)
        if not rec or not rec.get('remote'): print('BUFFER RETITLE %s: not in Buffer yet (it will be booked with the new title)' % key); continue
        if not item: print('BUFFER RETITLE %s: in Buffer but no approved entry to rebuild from, left alone' % key); continue
        post = ((P.api(q, {'i': {'id': rec['remote']}}).get('data') or {}).get('post') or {})
        if post.get('status') == 'sent' or not post:
            print('BUFFER RETITLE %s: %s, left alone' % (key, 'already posted' if post else 'Buffer does not show it')); continue
        if (post.get('text') or '').split('\n')[0] == new: print('BUFFER RETITLE %s: Buffer already shows the new title' % key); continue
        meta = {'instagram': {'type': 'reel', 'shouldShareToFeed': True}, 'tiktok': {'title': new}}[plat]
        inp = {'channelId': P.CHANNELS[plat], 'text': item['text'], 'schedulingType': 'automatic', 'mode': 'customScheduled', 'needsApproval': False,
               'saveToDraft': False, 'assets': [{'video': {'url': item['url'], 'metadata': {'thumbnailOffset': P._offset(item['url'])}}}],
               'metadata': {plat: meta}, 'dueAt': post['dueAt']}
        r = P.api('mutation($input:CreatePostInput!){createPost(input:$input){... on PostActionSuccess{post{id status dueAt}} ... on MutationError{message}}}', {'input': inp})
        np = (((r.get('data') or {}).get('createPost') or {}).get('post') or {})
        if not np.get('id'): print('BUFFER RETITLE %s: new post refused, old kept: %s' % (key, json.dumps(r)[:300])); continue
        back = ((P.api(q, {'i': {'id': np['id']}}).get('data') or {}).get('post') or {})
        if (back.get('text') or '').split('\n')[0] != new: print('BUFFER RETITLE %s: new post %s did not read back, old kept' % (key, np['id'])); continue
        d = P.api('mutation($i:DeletePostInput!){deletePost(input:$i){__typename ... on MutationError{message}}}', {'i': {'id': rec['remote']}})
        rec['remote_before'] = rec['remote']; rec['remote'] = np['id']; rec['due'] = np.get('dueAt', rec.get('due'))
        P.STATE.write_text(json.dumps(st, indent=1))
        print('BUFFER RETITLE %s: replaced %s with %s at %s, reads back %r (old delete: %s)' % (
            key, rec['remote_before'], np['id'], back.get('dueAt'), back['text'].split('\n')[0], ((d.get('data') or {}).get('deletePost') or {}).get('__typename')))
