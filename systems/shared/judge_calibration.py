"""QUALITY JUDGE CALIBRATION (owner: "good idea", 2026-12-21 12:46 PM CT; built 2026-12-21). Plan: studio-private PLATFORM.md,
section "Quality judge that predicts real viewers".

What it does, per channel (shelfmade, mindlore, howitticks, doodles):
 1. RECORDED scores: joins the judge scores we already keep (ShelfMade First Viewer log lab/first-viewer.jsonl on branch
    sys-shelfmade-lab; How It Ticks rank file on sys-howitticks-lab) with real numbers by title.
 2. BACKFILL, text judge: takes the channel's own ripe Shorts (public, posted 48 h or more before the analytics were
    collected), and asks the shared free AI (systems/shared/ai.py) to score each title twice:
      before = plain prompt (no examples)
      after  = improved prompt: the channel's own 3 best and 3 worst real Shorts as examples (those 6 are left out of the
               scored set, so the test is fair), plus a separate first-3-seconds score from the title alone.
    It measures the Spearman rank correlation of each score with the real metric.
 3. GATE: a channel qualifies only when a method reaches correlation >= GATE_RHO on >= GATE_N Shorts. Until then the
    judge is REPORT ONLY for that channel. When qualified, gate() returns 'remake' for a score under the channel's
    bottom-quarter line (never a stop: the lane posts the next approved video and remakes this one).

Metric, named: YouTube Analytics averageViewPercentage ("avgPercent", data/analytics/<channel>.json, analytics.yml).
How It Ticks has no avgPercent in its analytics file, so it uses VIEWS (lifetime) and says so.
Note: avgPercent is the lifetime number read on the collection day, not a number frozen at exactly 48 h. Ripe means the
Short was at least 48 h old on that day.

Usage:  python systems/shared/judge_calibration.py run [out.json]      (needs the free AI keys in the environment)
        python systems/shared/judge_calibration.py gate <channel> <score>
"""
import json, os, re, sys, datetime, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
CHANNELS = ('shelfmade', 'mindlore', 'howitticks', 'doodles')
GATE_RHO, GATE_N = 0.5, 20
OUT = ROOT / 'data/judge/calibration.json'
MAX_SCORED = 40          # per channel per run, keeps the free AI calls to 2 per channel


def norm(t):
    t = re.sub(r'[^\x00-\x7f]', '', str(t or '').lower())
    return ' '.join(re.sub(r'[^a-z0-9 ]', ' ', t).split())


def spearman(xs, ys):
    """Spearman rank correlation with average ranks for ties; None when fewer than 4 pairs or no spread."""
    if len(xs) < 4 or len(set(xs)) < 2 or len(set(ys)) < 2: return None
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]: j += 1
            for k in range(i, j + 1): r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    a, b = ranks(xs), ranks(ys); ma, mb = statistics.mean(a), statistics.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return round(num / den, 3) if den else None


def ripe(channel):
    """The channel's Shorts with real numbers: public, posted >= 48 h before collection, with the channel's metric."""
    p = ROOT / ('data/analytics/%s.json' % channel)
    if not p.exists(): return [], None, None
    an = json.loads(p.read_text())
    col = str(an.get('collected') or '')[:10]
    try: cut = datetime.datetime.fromisoformat(col) - datetime.timedelta(hours=48)
    except ValueError: cut = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=48)
    metric = 'avgPercent' if any(v.get('avgPercent') is not None for v in an.get('videos', [])) else 'views'
    out = []
    for v in an.get('videos', []):
        pub = str(v.get('published') or '')[:19]
        try: t = datetime.datetime.fromisoformat(pub)
        except ValueError: continue
        if v.get('privacy', 'public') != 'public' or t > cut or not v.get('views'): continue
        if v.get(metric) is None: continue
        d = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', str(v.get('duration') or ''))
        if d and v.get('duration') and int(d.group(1) or 0) * 3600 + int(d.group(2) or 0) * 60 + int(d.group(3) or 0) > 180: continue   # Shorts only
        out.append({'id': v.get('id'), 'title': v.get('title', ''), 'published': pub, 'real': float(v[metric]), 'views': v.get('views')})
    out.sort(key=lambda r: r['published'])
    return out, metric, col


def recorded(channel, rows):
    """Judge scores already kept, joined by title. Files are passed in by the workflow (see judge-calibrate.yml)."""
    by = {norm(r['title']): r for r in rows}; pairs = []
    if channel == 'shelfmade':
        f = ROOT / 'lab/first-viewer.jsonl'
        for line in (f.read_text().splitlines() if f.exists() else []):
            try: j = json.loads(line)
            except ValueError: continue
            r = by.get(norm(j.get('title')))
            if r and j.get('score') is not None: pairs.append((float(j['score']), r['real']))
    if channel == 'howitticks':
        f = ROOT / 'lab/ht-rank.json'
        if f.exists():
            j = json.loads(f.read_text())
            for row in j.get('rows', []):
                if row.get('stayed') is not None and row.get('games'):
                    pairs.append((row['wins'] / row['games'], float(row['stayed'])))
    return {'n': len(pairs), 'rho': spearman([a for a, _ in pairs], [b for _, b in pairs]) if pairs else None,
            'source': {'shelfmade': 'First Viewer log (video frames)', 'howitticks': 'First Viewer rank, metric stayed %'}.get(channel, 'none kept for posted Shorts')}


SYS = 'You judge YouTube Shorts. Be strict and honest. Answer JSON only.'
BASE = ('Channel: {ch}. For each Short below, guess how well real viewers keep watching it (1 = most swipe away, 10 = most watch '
        'to the end), from the title alone. Answer JSON: {{"scores": [{{"i": number, "score": 1-10}}]}}\n{items}')
BETTER = ('Channel: {ch}. Here are this channel\'s own Shorts with their REAL results ({metric}):\n{examples}\n'
          'Now for each new Short below give two scores from 1 to 10: "first3" = would a scroller stop in the first 3 seconds '
          'for this title, and "score" = how well viewers will keep watching to the end, judged against the real examples '
          'above. Answer JSON: {{"scores": [{{"i": number, "first3": 1-10, "score": 1-10}}]}}\n{items}')
NAMES = {'shelfmade': 'ShelfMade (whiteboard book ideas)', 'mindlore': 'MindLore (psychology facts)',
         'howitticks': 'How It Ticks (3D how machines work)', 'doodles': 'Doodles (Leo and Mia cartoon stories)'}


def judge(channel, rows, metric):
    """Backfill: before and after correlations on the same Shorts (the 6 example Shorts left out)."""
    from systems.shared import ai
    if len(rows) < 10: return {'n': len(rows), 'note': 'fewer than 10 ripe Shorts: not scored'}
    srt = sorted(rows, key=lambda r: r['real'])
    ex = srt[-3:] + srt[:3]; ex_ids = {r['id'] for r in ex}
    test = [r for r in rows if r['id'] not in ex_ids][-MAX_SCORED:]
    items = '\n'.join('%d. %s' % (i, r['title']) for i, r in enumerate(test))
    examples = '\n'.join('- "%s": %s %s' % (r['title'], metric, round(r['real'], 1)) for r in ex)
    res = {'n': len(test), 'metric': metric, 'examples': [r['title'] for r in ex]}
    for name, prompt in (('before', BASE.format(ch=NAMES[channel], items=items)),
                         ('after', BETTER.format(ch=NAMES[channel], metric=metric, examples=examples, items=items))):
        try:
            j = ai.ask_json(SYS, prompt, label='judge calibration %s %s' % (channel, name), temperature=0, max_tokens=3000)
        except Exception as e:
            res[name] = {'error': str(e)[:120]}; continue
        got = {int(s.get('i', -1)): s for s in (j.get('scores') or []) if isinstance(s, dict)}
        pairs = [(float(got[i]['score']), test[i]['real']) for i in range(len(test)) if i in got and got[i].get('score') is not None]
        r = {'answered': len(pairs), 'rho': spearman([a for a, _ in pairs], [b for _, b in pairs]),
             'scores': [got.get(i, {}).get('score') for i in range(len(test))]}
        if name == 'after':
            f3 = [(float(got[i]['first3']), test[i]['real']) for i in range(len(test)) if i in got and got[i].get('first3') is not None]
            r['first3_rho'] = spearman([a for a, _ in f3], [b for _, b in f3])
        res[name] = r
    return res


def verdict(ch):
    best = None
    for k in ('recorded', 'before', 'after'):
        d = ch.get(k) or {}
        n = d.get('n') if k == 'recorded' else d.get('answered')
        if d.get('rho') is not None and (best is None or d['rho'] > best[1]): best = (k, d['rho'], n or 0)
    ok = bool(best and best[1] >= GATE_RHO and best[2] >= GATE_N)
    line = None
    if ok and best[0] in ('before', 'after'):
        sc = sorted(s for s in ch[best[0]].get('scores', []) if s is not None)
        line = sc[len(sc) // 4] if sc else None
    return {'qualified': ok, 'best': best, 'bottom_quarter_line': line,
            'mode': 'GATE (remake below the line)' if ok else 'REPORT ONLY (needs correlation >= %.1f on >= %d Shorts)' % (GATE_RHO, GATE_N)}


def run(out=OUT):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime('%Y-%m-%dT%H:%MZ'); rep = {'at': now, 'gate_rule': 'rho >= %.1f on >= %d Shorts' % (GATE_RHO, GATE_N), 'channels': {}}
    for c in CHANNELS:
        rows, metric, col = ripe(c)
        ch = {'metric': metric, 'analytics_collected': col, 'ripe': len(rows), 'recorded': recorded(c, rows)}
        if os.environ.get('JUDGE_NO_AI') != '1':
            j = judge(c, rows, metric); ch['before'] = j.get('before'); ch['after'] = j.get('after'); ch['scored'] = j.get('n'); ch['examples'] = j.get('examples'); ch['note'] = j.get('note')
        ch['verdict'] = verdict(ch)
        rep['channels'][c] = ch
        print('JUDGE CALIBRATION %s metric=%s ripe=%d recorded n=%s rho=%s | before rho=%s | after rho=%s first3 rho=%s | %s' % (
            c, metric, len(rows), ch['recorded']['n'], ch['recorded']['rho'], (ch.get('before') or {}).get('rho'),
            (ch.get('after') or {}).get('rho'), (ch.get('after') or {}).get('first3_rho'), ch['verdict']['mode']))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    hist = Path(out).with_name('calibration-history.jsonl')
    with hist.open('a') as h:
        h.write(json.dumps({'at': now, **{c: {k: (v.get('rho') if isinstance(v, dict) else v) for k, v in d.items() if k in ('recorded', 'before', 'after', 'ripe')} for c, d in rep['channels'].items()}}) + '\n')
    Path(out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    return rep


def gate(channel, score, path=OUT):
    """'remake' | 'ok' | 'report_only'. Never 'stop': the lane posts the next approved video when this says remake."""
    try: v = json.loads(Path(path).read_text())['channels'][channel]['verdict']
    except Exception: return 'report_only'
    if not v.get('qualified') or v.get('bottom_quarter_line') is None or score is None: return 'report_only'
    return 'remake' if float(score) < float(v['bottom_quarter_line']) else 'ok'


if __name__ == '__main__':
    if sys.argv[1:2] == ['gate']:
        print(gate(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else None))
    else:
        run(sys.argv[2] if len(sys.argv) > 2 else OUT)
