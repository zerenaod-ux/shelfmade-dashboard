"""REPLACE a booked Doodles Short with a better cut of the same story, in the same slot, on all three platforms.
2026-12-22, owner (voice, 1:33 PM CT): keep the Dec 24 9 PM CT slot filled with the best version. First use: gh749, the spider story.

  REPLACE='gh749-dd=<release tag>'   the release holds final.mp4 and POST_THIS.txt (title, blank line, text)
Order, so a slot can never be empty or doubled for long:
  1. the file is hosted (same host as every review card) and the approved list points all three platforms at it;
  2. YouTube: the new video goes up into the SAME publish time; only when YouTube returns it is the old one moved to the
     holding date, private. Nothing is deleted there; state['parked'] keeps the old video id;
  3. Instagram and TikTok: systems/shared/buffer_retitle.py makes a new post at the same time and removes the old one only
     after the new one reads back.
Refuses: a post not booked, due within 60 minutes, already replaced by this release, a title that breaks the title rule."""
import datetime, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
os.environ['BRAND'] = 'doodles'


def plan(state, tag, rel, title, now, title_ok):
    """(booking, '') when the swap may go ahead, else (None, why). Pure, tested."""
    rec = (state.get('done') or {}).get(tag + '-youtube')
    if not rec or not rec.get('video'): return None, 'not booked here'
    if rec.get('from_release') == rel: return None, 'already replaced by this release'
    if (rec.get('due') or '') <= (now + datetime.timedelta(minutes=60)).strftime('%Y-%m-%dT%H:%M:%S'): return None, 'due within an hour or already out'
    if not title_ok: return None, 'the title breaks the title rule'
    return rec, ''


def point(items, tag, url, text):
    """The approved entries of this story get the new file and text (the title follows in buffer_retitle)."""
    n = 0
    for i in items:
        if i.get('id') in (tag + '-youtube', tag + '-instagram', tag + '-tiktok'):
            i.setdefault('url_before', i.get('url')); i['url'] = url; i['text'] = text; n += 1
    return n


def main():
    sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]; os.chdir(ROOT)
    import title_rule, review_publish, yt_direct as Y
    tag, _, rel = os.environ['REPLACE'].strip().partition('=')
    state = json.loads(Y.STATE.read_text()); now = datetime.datetime.now(datetime.timezone.utc); stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(['gh', 'release', 'download', rel, '-D', str(tmp), '-p', 'final.mp4', '-p', 'POST_THIS.txt'], check=True)
    title, _, text = (tmp / 'POST_THIS.txt').read_text().strip().partition('\n\n'); title = title.strip()
    rec, why = plan(state, tag, rel, title, now, title_rule.ok(title, 'doodles'))
    if not rec: raise SystemExit('REPLACE %s refused: %s' % (tag, why))
    text = title + '\n\n' + text.strip()
    url = review_publish.cloud_upload(tmp / 'final.mp4', 'doodles'); print('hosted', url)
    ap = json.loads(Y.APPROVED.read_text()); n = point(ap['items'], tag, url, text)
    print('approved entries pointed at the new file:', n)
    desc = text + ('' if Y.DESC_TAIL.split()[0].lower() in text.lower() else Y.DESC_TAIL)
    access = Y.token(); res = Y.upload(access, url, title, desc, rec['due'])
    if not res.get('id'): raise SystemExit('REPLACE %s: YouTube returned no new video, the old one stays' % tag)
    key = tag + '-youtube'; old = rec['video']
    state['done'][key] = {'video': res['id'], 'due': rec['due'], 'title': title, 'by': 'youtube-api', 'from_release': rel, 'replaces': old, 'swapped_at': stamp}
    if Y.LAST_COVER[0]: state['done'][key]['cover'] = Y.LAST_COVER[0]
    p = {k: v for k, v in rec.items() if k != 'due'}
    p.update(was_due=rec['due'], parked_at=stamp, holding_publishAt=Y.HOLD, hold_confirmed=False, why='replaced by a better cut of the same story: %s (%s)' % (res['id'], rel))
    state.setdefault('parked', {})['%s@%s' % (key, old)] = p
    save = lambda: Y.STATE.write_text(json.dumps(state, indent=1) + '\n')
    save(); Y.APPROVED.write_text(json.dumps(ap, indent=1, ensure_ascii=False) + '\n')
    p['hold_confirmed'] = Y._hold(access, old); save()
    print('REPLACED %s  new %s %r at %s   old %s %s' % (tag, res['id'], title, rec['due'], old, 'parked' if p['hold_confirmed'] else 'STILL ON ITS SLOT'))
    Y._social_retitle(tag, title)
    if not p['hold_confirmed']: raise SystemExit('the old video could not be moved off the slot: run PARK for it')


if __name__ == '__main__': main()
