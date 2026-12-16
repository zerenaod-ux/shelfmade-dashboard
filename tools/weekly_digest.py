"""Weekly digest for the Studio app Today card (owner wish 2026-12-16: "make the six systems easy to handle").

Every Sunday evening it writes docs/app/status/digest.json: a short plain-English summary of the week.
  * YouTube views gained per channel since last week (data/analytics/<channel>.json, snapshot kept in data/digest/history.json)
  * new videos posted per channel this week (published dates in the same files)
  * jobs that failed this week in the two public repos, and how many passed on a later run
  * what was built: the week's commit titles written by people, not bots (public repos only)
  * How It Ticks learning: the current title rule (docs/app/ht-learning.json)
Public-safe (PRIVACY-RULES.md): only numbers, channel names and commit titles that are already public.
Needs GH_TOKEN (read-only use of the GitHub API)."""
import datetime, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = {'shelfmade': 'ShelfMade', 'mindlore': 'MindLore', 'doodles': 'Doodles', 'howitticks': 'How It Ticks', 'gearytown': 'Geary Town'}
REPOS = ['zerenaod-ux/shelfmade-dashboard', 'zerenaod-ux/content-engine']
HIST = ROOT / 'data' / 'digest' / 'history.json'
OUT = ROOT / 'docs' / 'app' / 'status' / 'digest.json'
BOT_WORDS = ('state', 'seen', 'review:', 'review video', 'radar', 'stats', 'doctor', 'publisher:', 'autopilot', 'kids yt',
             'kids queue', 'record ', 'daily ', 'heartbeat', 'scorecard', 'morning check', 'ht learn', 'snapshot', 'queue')


def gh(path):
    return json.loads(subprocess.run(['gh', 'api', path], check=True, capture_output=True, text=True).stdout)


def channel_numbers(since):
    out = {}
    for key, name in CHANNELS.items():
        f = ROOT / 'data' / 'analytics' / f'{key}.json'
        if not f.is_file(): continue
        d = json.loads(f.read_text()); vids = [v for v in d.get('videos', []) if v.get('privacy', 'public') == 'public']
        new = [v for v in vids if (v.get('published') or '')[:10] >= since]
        out[key] = {'name': name, 'views': sum(int(v.get('views') or 0) for v in vids), 'new': len(new),
                    'subs': d.get('subscribers')}
    return out


def runs_summary(since_iso):
    failed = passed_later = 0
    for repo in REPOS:
        runs = []
        for page in range(1, 11):   # up to 1,000 runs a week per repo
            try: got = gh(f'repos/{repo}/actions/runs?per_page=100&page={page}&created=>{since_iso}').get('workflow_runs', [])
            except Exception: break
            runs += got
            if len(got) < 100: break
        by = {}
        for r in runs: by.setdefault(r['name'], []).append(r)
        for name, rs in by.items():
            rs.sort(key=lambda r: r['created_at'])
            for i, r in enumerate(rs):
                if r.get('conclusion') == 'failure':
                    failed += 1
                    if any(x.get('conclusion') == 'success' for x in rs[i + 1:]): passed_later += 1
    return failed, passed_later


def built(since_iso):
    titles = []
    for repo in REPOS:
        try: cs = gh(f'repos/{repo}/commits?since={since_iso}&per_page=100')
        except Exception: continue
        for c in cs:
            a = (c.get('author') or {}).get('login') or ''; msg = c['commit']['message'].split('\n')[0].strip()
            if a.endswith('[bot]') or 'bot' in (c['commit']['author'].get('name') or '').lower(): continue
            if any(w in msg.lower() for w in BOT_WORDS) or len(msg) < 12: continue
            titles.append(msg)
    seen, out = set(), []
    for t in titles:
        k = t.lower()[:40]
        if k not in seen: seen.add(k); out.append(t)
    return out


def main(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    since = (now - datetime.timedelta(days=7)); since_d, since_iso = since.date().isoformat(), since.strftime('%Y-%m-%dT%H:%M:%SZ')
    nums = channel_numbers(since_d)
    hist = json.loads(HIST.read_text()) if HIST.is_file() else {'weeks': []}
    last = hist['weeks'][-1]['views'] if hist['weeks'] else {}
    lines = []
    for k, v in nums.items():
        gain = (v['views'] - last[k]) if k in last else None
        lines.append(f"{v['name']}: {v['new']} new video{'s' if v['new'] != 1 else ''} on YouTube"
                     + (f", +{gain:,} views this week" if gain is not None else f", {v['views']:,} views in total (first week, no comparison yet)"))
    failed, fixed = runs_summary(since_iso)
    lines.append(f"Jobs: {failed} failed run{'s' if failed != 1 else ''} this week, {fixed} of them passed on a later run.")
    b = built(since_iso)
    if b: lines.append('Built this week (' + str(len(b)) + ' changes), for example: ' + '; '.join(b[:6]) + '.')
    try:
        r = (json.loads((ROOT / 'docs/app/ht-learning.json').read_text()).get('rules') or {}).get('opener')
        if r: lines.append(f"How It Ticks learning: titles starting with \"{r['prefer']}\" get {r['ratio']}x the views of \"{r['demote']}\" ({r['median'][r['prefer']]} vs {r['median'][r['demote']]} median views).")
    except (OSError, ValueError, KeyError): pass
    week = f"{since_d} to {now.date().isoformat()}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'week': week, 'made': now.isoformat(timespec='minutes'), 'text': '\n'.join(lines)}, indent=1, ensure_ascii=False) + '\n')
    hist['weeks'] = (hist['weeks'] + [{'week': week, 'views': {k: v['views'] for k, v in nums.items()}}])[-26:]
    HIST.parent.mkdir(parents=True, exist_ok=True); HIST.write_text(json.dumps(hist, indent=1) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
