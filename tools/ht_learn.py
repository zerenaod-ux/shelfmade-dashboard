"""How It Ticks learning loop (owner yes 2026-12-16 4:51 AM CT: "compares views every week and updates its title and topic
rules to match whatever's winning").

Daily (read only): list every How It Ticks upload with the YouTube API (key YT_REFRESH_TOKEN_HOWITTICKS, checked to be the
How It Ticks channel), save a views snapshot per video in data/howitticks/views-history.json. Snapshots make the views at
48 hours and at 7 days exact from now on; before the first snapshot a video only has "views now".
Weekly (Sunday run, or HT_LEARN_FORCE=1): group videos by title pattern (curiosity vs plain "How a X Works"), opener
(Why vs How), look (3D vs 2D) and length, compare medians with honest sample counts, and write docs/app/ht-learning.json.
content-engine reads that file (studio_lib/winners.py hint) when it picks the next topic and title; the Studio app shows one line.
Rules move slowly: a pattern is preferred only with 3+ videos on each side and a median at least 1.3x the other side,
at most 2 rule changes a week, every change logged with its numbers. Nothing is invented: no numbers, no claims."""
import datetime, json, os, re, statistics, sys, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yt_ht import CHANNEL, http, token   # same key and channel check as the uploader

HIST = Path('data/howitticks/views-history.json')
OUT = Path('docs/app/ht-learning.json')
LOG = Path('data/howitticks/ht-learning-log.json')
STATE = Path('data/howitticks/yt-api-state.json')
RAW = 'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/data/scenes/videos.json'
NOW = datetime.datetime.now(datetime.timezone.utc)
RETITLE_DAY = datetime.datetime(2026, 12, 16, 3, 50, tzinfo=datetime.timezone.utc)   # curiosity re-titles (before the first snapshot)


def get(path, access, **q):
    with http('https://www.googleapis.com/youtube/v3/' + path + '?' + urllib.parse.urlencode(q),
              headers={'Authorization': 'Bearer ' + access}) as r:
        return json.load(r)


def secs(iso):   # PT1M5S -> 65
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def plain(t):   # same test as content-engine ce_publisher.title_plain
    return bool(re.match(r"^How (a|an|the|your) .*\bWorks?\b", re.sub(r"[^\w\s']", '', t).strip(), re.I))


def uploads(access):
    pl = get('channels', access, part='contentDetails', id=CHANNEL)['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    ids, page = [], None
    while True:
        r = get('playlistItems', access, part='contentDetails', playlistId=pl, maxResults=50, **({'pageToken': page} if page else {}))
        ids += [i['contentDetails']['videoId'] for i in r.get('items', [])]
        page = r.get('nextPageToken')
        if not page: return ids


def details(access, ids):
    out = []
    for i in range(0, len(ids), 50):
        r = get('videos', access, part='snippet,statistics,contentDetails,status', id=','.join(ids[i:i + 50]))
        for v in r.get('items', []):
            st = v.get('status', {})
            if st.get('privacyStatus') != 'public': continue   # scheduled/private: no views yet
            out.append({'id': v['id'], 'title': v['snippet']['title'], 'published': v['snippet']['publishedAt'],
                        'views': int(v.get('statistics', {}).get('viewCount', 0)), 'seconds': secs(v['contentDetails'].get('duration'))})
    return out


def snapshot(vids, hist):
    for v in vids:
        h = hist.setdefault(v['id'], {'published': v['published'], 'titles': [], 'snaps': []})
        if not h['titles'] or h['titles'][-1]['t'] != v['title']:
            h['titles'].append({'t': v['title'], 'from': NOW.isoformat(timespec='minutes')})
        h['snaps'].append([NOW.isoformat(timespec='minutes'), v['views']])
        h['snaps'] = h['snaps'][-120:]
    return hist


def at_age(h, hours, slack):
    """Views at an exact age from the snapshot nearest that age (within slack hours); None when no snapshot is close."""
    pub = datetime.datetime.fromisoformat(h['published'].replace('Z', '+00:00'))
    best = None
    for t, n in h['snaps']:
        age = (datetime.datetime.fromisoformat(t) - pub).total_seconds() / 3600
        if abs(age - hours) <= slack and (best is None or abs(age - hours) < best[0]): best = (abs(age - hours), n)
    return best[1] if best else None


def tag_map():
    try:
        st = json.loads(STATE.read_text())['done']
        return {v['video']: k for k, v in st.items() if isinstance(v, dict) and v.get('video')}
    except (OSError, ValueError, KeyError):
        return {}


def looks(vid_tag, title, ce):
    row = ce.get(vid_tag) or ce.get(('title', re.sub(r'\W', '', title.lower())))
    origin = str((row or {}).get('generation_origin') or (row or {}).get('topic') or '')
    return '3D' if re.search(r'3d|blender', origin, re.I) else ('2D' if row else 'unknown')


def rows(hist, vids):
    try:
        with urllib.request.urlopen(urllib.request.Request(RAW, headers={'User-Agent': 'ht-learn'}), timeout=30) as r: cev = json.load(r)
    except Exception:
        cev = []
    ce = {}
    for x in cev if isinstance(cev, list) else []:
        if isinstance(x, dict):
            ce[x.get('tag')] = x; ce[('title', re.sub(r'\W', '', str(x.get('title', '')).lower()))] = x
    tags = tag_map(); out = []
    try: states = {v['video']: v for v in json.loads(STATE.read_text())['done'].values() if isinstance(v, dict) and v.get('video')}
    except (OSError, ValueError, KeyError): states = {}
    for v in vids:
        h = hist[v['id']]; pub = datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))
        age_d = (NOW - pub).total_seconds() / 86400
        # A title changed while the video was already public (and under 7 days old) mixes two titles: keep it out of the
        # title-pattern test. Known from the uploader's state (first title) and from the daily title history.
        orig = re.sub(r'\W', '', str(states.get(v['id'], {}).get('title') or h['titles'][0]['t']).lower())
        changed_at = None
        if orig != re.sub(r'\W', '', v['title'].lower()):
            changed_at = datetime.datetime.fromisoformat(h['titles'][-1]['from']) if len(h['titles']) > 1 else RETITLE_DAY
        retitled_late = bool(changed_at and pub < changed_at and (changed_at - pub).days < 7)
        v48 = at_age(h, 48, 12); v7 = at_age(h, 168, 24)
        first_t, first_n = h['snaps'][0]
        first_age = (datetime.datetime.fromisoformat(first_t) - pub).days
        if v7 is not None: v7_note = 'exact'
        elif first_age >= 7: v7, v7_note = first_n, 'first seen at 7+ days'   # older than the snapshots: a fair stand-in
        else: v7_note = None
        out.append({'id': v['id'], 'title': v['title'], 'views': v['views'], 'age_days': round(age_d, 1), 'seconds': v['seconds'],
                    'v48': v48, 'v7': v7, 'v7_kind': v7_note, 'views2d': v['views'] if age_d >= 2 else None,
                    'pattern': 'plain' if plain(v['title']) else 'curiosity', 'opener': v['title'].split()[0] if v['title'] else '',
                    'look': looks(tags.get(v['id']), v['title'], ce),
                    'length': 'under 45 s' if v['seconds'] < 45 else ('45 to 60 s' if v['seconds'] <= 60 else 'over 60 s'),
                    'retitled_early': bool(retitled_late)})
    return out


def compare(rs, key, metric):
    groups = {}
    for r in rs:
        if r[metric] is None or (key == 'pattern' and r['retitled_early']): continue
        groups.setdefault(r[key], []).append(r[metric])
    return {g: {'n': len(v), 'median': int(statistics.median(v))} for g, v in groups.items()}


def decide(table):
    ok = {g: d for g, d in table.items() if d['n'] >= 3 and g not in ('', 'unknown')}
    if len(ok) < 2: return None
    best = max(ok, key=lambda g: ok[g]['median']); rest = [g for g in ok if g != best]
    worst = min(rest, key=lambda g: ok[g]['median'])
    if ok[worst]['median'] == 0 or ok[best]['median'] / max(1, ok[worst]['median']) < 1.3: return None
    return {'prefer': best, 'demote': worst, 'ratio': round(ok[best]['median'] / max(1, ok[worst]['median']), 2),
            'n': {best: ok[best]['n'], worst: ok[worst]['n']}, 'median': {best: ok[best]['median'], worst: ok[worst]['median']},
            'confidence': 'low' if min(ok[best]['n'], ok[worst]['n']) < 5 else 'medium'}


GUIDE = {'pattern': {'curiosity': 'Curiosity titles that name the hidden part or the surprise ("Why a Tiny Ball Locks Your Seatbelt")',
                     'plain': 'Plain "How a X Works" titles'},
         'opener': {'Why': 'Titles that start with "Why"', 'How': 'Titles that start with "How"'},
         'look': {'3D': 'The realistic shiny 3D look', '2D': 'The 2D look'},
         'length': {}}


def main():
    access = token()
    hist = json.loads(HIST.read_text()) if HIST.is_file() else {}
    vids = details(access, uploads(access))
    hist = snapshot(vids, hist)
    HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps(hist, indent=0) + '\n')
    print('snapshot:', len(vids), 'public videos')
    weekly = NOW.astimezone(datetime.timezone(datetime.timedelta(hours=-6))).weekday() == 6 or os.environ.get('HT_LEARN_FORCE') == '1'
    if not weekly and OUT.is_file(): return
    rs = rows(hist, vids)
    # 7-day views first; where they cannot decide, exact 48-hour views; on the first weeks, "views now" of videos 2+ days old.
    names = {'v7': 'views at 7 days', 'v48': 'views at 48 hours', 'views2d': 'views now (videos 2+ days old; exact 48 h / 7 day views build up from daily snapshots)'}
    tables, chosen = {}, {}
    for k in ('pattern', 'opener', 'look', 'length'):
        for m in ('v7', 'v48', 'views2d'):
            t = compare(rs, k, m)
            if decide(t) or m == 'views2d':
                tables[k], chosen[k] = t, m; break
    metric = 'v7'
    old = json.loads(OUT.read_text()) if OUT.is_file() else {}
    old_rules = old.get('rules', {})
    # Only exact 48-hour or 7-day views can set a rule; "views so far" mixes old and new videos, so it is shown as an early signal only.
    rules = {k: v for k, v in old_rules.items() if v and v.get('metric') in ('7-day views', '48-hour views')}
    changes, signals = [], {}
    for k, t in tables.items():
        d = decide(t)
        cur = old_rules.get(k)
        if d: d['metric'] = {'v7': '7-day views', 'v48': '48-hour views', 'views2d': 'views so far'}[chosen[k]]
        if d and chosen[k] == 'views2d':
            signals[k] = d; continue
        if d and (not cur or cur.get('prefer') != d['prefer']) and len(changes) < 2:
            rules[k] = d; changes.append({'at': NOW.isoformat(timespec='minutes'), 'rule': k, 'now': d,
                                          'was': cur, 'why': f"{d['prefer']} median {d['median'][d['prefer']]} views (n={d['n'][d['prefer']]}) vs "
                                                             f"{d['demote']} {d['median'][d['demote']]} (n={d['n'][d['demote']]}), {d['ratio']}x"})
        elif d and cur: rules[k] = d   # same winner: refresh its numbers
    hint = []
    for k, d in rules.items():
        if not d: continue
        good = GUIDE.get(k, {}).get(d['prefer'], f"{k} {d['prefer']}"); bad = GUIDE.get(k, {}).get(d['demote'], f"{k} {d['demote']}")
        hint.append(f"{good} got {d['ratio']}x the {d.get('metric', 'views')} of {bad[0].lower() + bad[1:]} ({d['n'][d['prefer']]} vs {d['n'][d['demote']]} videos, {d['confidence']} confidence)")
    top = sorted(rs, key=lambda r: -r['views'])[:5]
    report = {'updated': NOW.isoformat(timespec='minutes'), 'policy': 'ht-learning-v1', 'metric': {k: names[m] for k, m in chosen.items()},
              'videos': len(rs), 'tables': tables, 'rules': rules, 'early_signals': signals, 'hint': '. '.join(hint),
              'top': [{'title': r['title'], 'views': r['views'], 'age_days': r['age_days']} for r in top],
              'bottom': [{'title': r['title'], 'views': r['views'], 'age_days': r['age_days']} for r in sorted([r for r in rs if r['age_days'] >= 2], key=lambda r: r['views'])[:3]],
              'changes': changes, 'rows': rs}
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n')
    log = json.loads(LOG.read_text()) if LOG.is_file() else []
    log.append({'at': report['updated'], 'videos': len(rs), 'metric': report['metric'], 'changes': changes, 'hint': report['hint']})
    LOG.write_text(json.dumps(log[-60:], indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: report[k] for k in ('videos', 'metric', 'tables', 'hint', 'early_signals', 'changes', 'top', 'bottom')}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
