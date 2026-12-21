"""ONE CARD PER FILM for How It Ticks (studio road plan 2026-12-19, step 0.6).

Phase "mirror": the cards are BUILT FROM the old records and change nothing in them. Nothing renders, books or posts
from here. How It Ticks keeps its records in TWO repos, so this joins them by the film's tag.

Old records read:
  this repo (repo_root):   data/howitticks/yt-api-state.json   YouTube bookings: done, parked, to_park
                           scripts/ht3d/<topic>.json           the spoken words (each beat's "say")
  content-engine (ce_dir, a folder with the same paths, fetched by the job or made up by a test):
                           data/scenes/ht3d-cpu-queue.json     render queue: delivered, problem, rerender, brightness, seconds
                           data/scenes/videos.json             per tag: title, voice, no_post, source_release, seconds
                           data/scenes/review/index.json       owner decisions: folder saved or delete
                           publish/state.json                  Buffer bookings (Instagram, TikTok, old YouTube)
                           posting-slots.json                  Buffer slot times and queue limit (read by status.py)
A film gets a card when it is in the render queue, or is a 3D entry of videos.json (topic_key ends in -3d), or is a
full video (tag ce-long-), or is in the YouTube record. The old 2D films of the paused factory get no card.
Usage: python systems/howitticks/cards.py [repo_root] [ce_dir] [out_dir]
"""
import json, re, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules as R

CE_FILES = ('data/scenes/ht3d-cpu-queue.json', 'data/scenes/videos.json', 'data/scenes/review/index.json',
            'publish/state.json', 'posting-slots.json')
PLATFORMS = ('youtube', 'instagram', 'tiktok')


def need(p):
    """A record that cannot be read must stop the run. An empty mirror would look like an empty channel."""
    try: return json.loads(Path(p).read_text())
    except Exception as e: raise SystemExit('cannot read the record %s: %s' % (p, str(e)[:120]))


def words(root, topic):
    try: sc = json.loads((Path(root) / 'scripts' / 'ht3d' / (topic + '.json')).read_text())
    except Exception: return None
    return len(' '.join(str(b.get('say', '')) for b in sc.get('beats', [])).split())


def voice_of(v, q, yt, bella_from, andrew_from=None):
    """andrew, bella or unknown, with the reason (2026-12-21: Andrew is the target voice again, owner Dec 20; this used
    to return bella/old with Bella as the target, which reported 9 Andrew bookings as "OLD voice" on Dec 21).
    The caller sets None for a film that is not finished yet and for a full video."""
    for src, why in ((v.get('voice'), 'videos.json says %s'), ((yt or {}).get('voice'), 'the YouTube record says %s')):
        if src in ('andrew', 'bella'): return src, why % src
    rel = str(v.get('source_release') or q.get('checked_release') or '')
    m = re.search(r'-(\d{9,})$', rel)
    if m and andrew_from and int(m.group(1)) >= int(andrew_from): return 'andrew', 'rendered by run %s, after the switch back to Andrew' % m.group(1)
    if m and bella_from and int(m.group(1)) >= int(bella_from): return 'bella', 'rendered by run %s, in the Bella period' % m.group(1)
    return 'unknown', 'no voice mark and no render run to tell'


def build(root, ce, now=None, rules=None):
    root, ce = Path(root), Path(ce); rules = rules or R.load()
    now = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    queue = need(ce / CE_FILES[0]).get('films', [])
    videos = {v['tag']: v for v in need(ce / CE_FILES[1]) if v.get('tag')}
    review = {i['tag']: i for i in need(ce / CE_FILES[2]).get('items', []) if i.get('tag')}
    buf = need(ce / CE_FILES[3])
    api = need(root / 'data/howitticks/yt-api-state.json')
    qby = {f['tag']: f for f in queue if f.get('tag')}
    parked = {}
    for k, rec in api.get('parked', {}).items(): parked.setdefault(k.split('@')[0], []).append(rec)
    tags = list(qby)
    tags += [t for t, v in videos.items() if str(v.get('topic_key', '')).endswith('-3d') or t.startswith('ce-long-')]
    tags += [t for t in review if t.startswith('ce-long-')] + list(api.get('done', {})) + list(parked)
    wmin = int(rules.get('script_words_min', 140)); cards = {}
    for tag in dict.fromkeys(tags):
        q, v, rv = qby.get(tag, {}), videos.get(tag, {}), review.get(tag, {})
        a = api.get('done', {}).get(tag); b = buf.get('done', {}).get(tag + '/youtube')
        approved = rv.get('folder') == 'saved'; no_post = str(v.get('no_post', '')).lower() == 'true'
        full = tag.startswith('ce-long-') or (a or {}).get('kind') == 'full'
        voice, why = voice_of(v, q, None, rules.get('voice_bella_from_run'), rules.get('voice_andrew_from_run'))
        if full: voice, why = None, 'full video: its voice is not in any record'
        elif not v and not q.get('delivered'): voice, why = None, 'no finished film yet'
        state = ('delivered' if q.get('delivered') else 'problem' if q.get('problem') else 'waiting_for_render') if q else 'not_in_queue'
        nwords = words(root, q['topic']) if q.get('topic') else None
        secs = v.get('seconds') or q.get('seconds')
        c = {'id': tag, 'system': 'howitticks', 'kind': 'full' if full else 'short', 'topic': q.get('topic') or v.get('topic_key', ''),
             'title': (a or {}).get('title') or v.get('title') or q.get('title') or rv.get('title') or '',
             'voice': voice, 'voice_why': why, 'no_post': no_post, 'style_test': bool(v.get('style_test') or q.get('style_test')),
             'build': {'queue': state, 'problem': q.get('problem') or None, 'rerender': q.get('rerender'), 'seconds': float(secs) if secs else None,
                       'brightness': q.get('brightness'), 'release': v.get('source_release') or q.get('checked_release'), 'script_words': nwords},
             'review': {'decision': {'saved': 'approved', 'delete': 'skipped'}.get(rv.get('folder'), 'none'), 'at': rv.get('reviewed_at')},
             'publish': {}, 'problems': []}
        for plat in PLATFORMS:
            rec, by = (a, 'youtube-api') if plat == 'youtube' and a else (buf.get('done', {}).get(tag + '/' + plat), 'buffer')
            p = {'approved': approved and not no_post, 'booked': False, 'slot': None, 'public': False, 'parked': False}
            if rec:
                due = rec.get('due') or ''
                p.update({'booked': True, 'by': by, 'slot': due or None, 'video': rec.get('video') or rec.get('remote'),
                          'public': rec.get('public') == 'now' or bool(due and due[:19] <= now)})
            if plat == 'youtube':
                if a and b: c['problems'].append('booked on YouTube by BOTH Buffer and the YouTube API')
                if rec:   # the voice of the file that sits on YouTube, which can be older than the film's newest file
                    p['voice'] = rec.get('voice') if rec.get('voice') in ('andrew', 'bella') else (voice if voice and not v.get('previous_video') else 'unknown')   # the file on YouTube can be older than the film's newest file
                if parked.get(tag):
                    p['parked_videos'] = [{'video': x.get('video'), 'was_due': x.get('was_due'), 'why': x.get('why')} for x in parked[tag]]
                    if not rec: p['parked'] = True
            else:
                gone = buf.get('cancelled_for_revoice', {}).get(tag + '/' + plat)
                if gone: p['cancelled'] = {'was_due': gone.get('due'), 'why': gone.get('why')}
            c['publish'][plat] = p
        y = c['publish']['youtube']
        if y['booked'] and not y['public'] and y.get('voice') != 'andrew':
            c['problems'].append('booked on YouTube for %s NOT in Andrew (voice: %s)' % (y['slot'], y.get('voice')))
        if state == 'problem': c['problems'].append('render queue problem: %s' % q['problem'])
        if approved and not no_post and not y['booked'] and not y['parked']:
            c['problems'].append('approved but has no YouTube booking')
        if q and state != 'delivered' and nwords is not None and nwords < wmin:
            c['problems'].append('script has %d spoken words, the rule is at least %d' % (nwords, wmin))
        cards[tag] = c
    slots = {}
    for c in cards.values():
        y = c['publish']['youtube']
        if c['kind'] == 'short' and y['booked'] and y['slot'] and not y['public']: slots.setdefault(y['slot'], []).append(c['id'])
    for old, rec in (api.get('to_park') or {}).items():   # an old video that still holds its slot until it is set to Private
        if (rec.get('was_due') or '')[:19] > now: slots.setdefault(rec['was_due'], []).append('old video %s' % old)
    for due, ids in slots.items():
        if len(ids) > 1:
            for i in ids:
                if i in cards: cards[i]['problems'].append('two films in one YouTube slot %s: %s' % (due, ', '.join(ids)))
    return cards


def main(root='.', ce='ce', out='cards'):
    cards = build(root, ce); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for tag, c in cards.items():
        (out / (tag + '.json')).write_text(json.dumps(c, indent=1, ensure_ascii=False) + '\n')
    print('cards', len(cards), 'with problems', sum(1 for c in cards.values() if c['problems']))
    return cards


if __name__ == '__main__':
    main(*sys.argv[1:4])
