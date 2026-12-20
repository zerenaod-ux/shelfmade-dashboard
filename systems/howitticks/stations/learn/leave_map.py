"""Studio idea A2, LEAVING-POINT MAP, How It Ticks (2026-12-20). REPORT ONLY.
For each posted film: read YouTube's retention curve (Analytics API, audienceWatchRatio by elapsedVideoTimeRatio),
find where the curve falls hardest, and name the script sentence being spoken there, so the writer learns which line
loses people. The sentence is placed by word share of the script (beats read in order at an even pace); How It Ticks
voices are paced evenly, so this is close, not exact.
First question the idea left open: can a job read the curve with the keys we have? This tool answers it: it reads the
token's scopes and, if the Analytics scope is missing, writes that plainly instead of guessing.
Usage: leave_map.py films.json out_dir   (films.json = [{"tag", "video", "script"}])"""
import json, os, sys, urllib.parse, urllib.request, datetime
from pathlib import Path
AN = 'https://www.googleapis.com/auth/yt-analytics.readonly'


def http_json(url, data=None, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, data, headers or {}), timeout=60) as r: return json.load(r)


def token():
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ['YT_REFRESH_TOKEN_HOWITTICKS'], 'grant_type': 'refresh_token'}).encode()
    a = http_json('https://oauth2.googleapis.com/token', body)['access_token']
    scopes = http_json('https://oauth2.googleapis.com/tokeninfo?access_token=' + a).get('scope', '').split()
    return a, scopes


def sentences(script):
    out = []
    for b in script.get('beats', []):
        for s in [x.strip() for x in b.get('say', '').replace('?', '?|').replace('!', '!|').replace('. ', '.|').split('|') if x.strip()]:
            out.append({'beat': b.get('action'), 'text': s, 'words': len(s.split())})
    tot = sum(s['words'] for s in out) or 1; acc = 0
    for s in out: s['from'] = acc / tot; acc += s['words']; s['to'] = acc / tot
    return out


def worst_drop(curve, start=0.0):
    """curve: [(ratio, watch)] sorted. The steepest fall between neighbours after `start`."""
    best = None
    for (r0, w0), (r1, w1) in zip(curve, curve[1:]):
        if r0 < start: continue
        d = w0 - w1
        if best is None or d > best[2]: best = (r0, r1, d)
    return best


def sentence_at(sents, ratio):
    for s in sents:
        if s['from'] <= ratio < s['to']: return s
    return sents[-1] if sents else None


def curve_for(access, video):
    today = datetime.date.today()
    p = {'ids': 'channel==MINE', 'startDate': '2026-12-01', 'endDate': str(today), 'metrics': 'audienceWatchRatio',
         'dimensions': 'elapsedVideoTimeRatio', 'filters': 'video==' + video}
    r = http_json('https://youtubeanalytics.googleapis.com/v2/reports?' + urllib.parse.urlencode(p), headers={'Authorization': 'Bearer ' + access})
    return sorted((float(a), float(b)) for a, b in r.get('rows', []))


def report(tag, video, script, curve):
    sents = sentences(script); out = {'tag': tag, 'video': video, 'points': len(curve)}
    if len(curve) < 5: out['result'] = 'too few points (YouTube shows a curve only after enough views)'; return out
    early = worst_drop(curve, 0.0); later = worst_drop(curve, 0.15)
    for name, d in (('steepest_drop', early), ('steepest_drop_after_first_15pct', later)):
        if not d: continue
        s = sentence_at(sents, d[0])
        out[name] = {'at_ratio': round(d[0], 3), 'fall': round(d[2], 3), 'sentence': s and s['text'], 'beat': s and s['beat']}
    out['kept_at_10pct'] = next((round(w, 3) for r, w in curve if r >= .1), None)
    return out


def main(films_json, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    access, scopes = token()
    summary = {'read_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'analytics_scope': AN in scopes,
               'scopes': scopes, 'films': []}
    if AN not in scopes:
        summary['result'] = ('The How It Ticks key has no YouTube Analytics scope, so a job cannot read the leaving curve. '
                             'Only the owner can add it: sign in again for How It Ticks with the analytics scope. Until then '
                             'the curve is readable only in YouTube Studio.')
    else:
        for f in json.loads(Path(films_json).read_text()):
            try: summary['films'].append(report(f['tag'], f['video'], json.loads(Path(f['script']).read_text()), curve_for(access, f['video'])))
            except Exception as e: summary['films'].append({'tag': f['tag'], 'error': str(e)[:200]})
    (out / 'leave-map.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    print('LEAVE MAP', json.dumps({k: summary[k] for k in summary if k != 'scopes'}, ensure_ascii=False)[:3000])


if __name__ == '__main__':
    main(*sys.argv[1:3])
