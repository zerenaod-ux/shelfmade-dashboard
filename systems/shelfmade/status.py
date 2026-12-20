"""Status and rule check for ShelfMade, from the cards and rules.yml (road plan step 0.7). Read-only.
Prints plain lines and writes status.json. Exit code 1 when a rule is broken for TODAY or TOMORROW (Chicago time),
so the job goes red and is seen. A later day that is not full yet is printed as a WARNING, not a break.
Usage: python systems/shelfmade/status.py [repo_root] [out_json]"""
import json, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cards as C, rules as R
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo('America/Chicago')
except Exception:
    CT = datetime.timezone(datetime.timedelta(hours=-6))
UTC = datetime.timezone.utc


def report(cards, rules, now=None):
    now = now or datetime.datetime.now(UTC)
    need = int(rules.get('posts_per_day', 2)); shown = int(rules.get('status_days_shown', 4))
    hard = int(rules.get('booked_ahead_days_min', 1))            # days after today that must be full
    new_only = str(rules.get('new_style_only', 'true')).lower() == 'true'
    per_day = {}; wait_new = []; wait_old = []; old_future = []; broken = []; seen = set()
    for c in cards.values():
        for p in c['problems']:
            if p not in seen: seen.add(p); broken.append(p)
        for plat, q in c['publish'].items():       # 2026-12-20: Buffer platforms too (Instagram, TikTok), not only YouTube
            if plat != 'youtube' and q.get('slot') and q.get('state') == 'booked' and c.get('style') != 'creative' \
                    and C.when(q['slot']) > now:
                old_future.append('%s booked on %s for %s UTC by %s' % (c['id'], plat, q['slot'], q.get('by', '?')))
        y = c['publish'].get('youtube')
        if not y: continue
        if y['state'] == 'waiting': (wait_new if c.get('style') == 'creative' else wait_old).append(c['id'])
        if y.get('slot') and y['state'] in ('booked', 'public'):
            d = C.when(y['slot']).astimezone(CT)
            per_day.setdefault(d.date().isoformat(), []).append(
                '%s %s %s (%s%s)' % (d.strftime('%H:%M'), c['id'], c['title'][:34], y.get('by', '?'),
                                     '' if c.get('style') == 'creative' else ', OLD STYLE'))
            if y['state'] == 'booked' and c.get('style') != 'creative':
                old_future.append('%s booked for %s CT by %s' % (c['id'], d.strftime('%Y-%m-%d %H:%M'), y.get('by', '?')))
    today = now.astimezone(CT).date(); lines = []; warnings = []
    for k in range(shown):
        d = (today + datetime.timedelta(days=k)).isoformat(); n = len(per_day.get(d, []))
        lines.append('%s: %d of %d YouTube posts  %s' % (d, n, need, '; '.join(sorted(per_day.get(d, [])))))
        if n < need:
            msg = '%s has %d YouTube posts, the rule is %d a day' % (d, n, need)
            (broken if k <= hard else warnings).append(msg)
    if new_only:
        broken += ['old style on the schedule, the rule is new style only: ' + o for o in sorted(old_future)]
    full = 0                                                      # full days in a row, counted from tomorrow
    while len(per_day.get((today + datetime.timedelta(days=full + 1)).isoformat(), [])) >= need: full += 1
    last = max([d for d in per_day] or ['none'])
    return {'system': 'shelfmade', 'read_at': now.strftime('%Y-%m-%dT%H:%MZ'),
            'read_at_chicago': now.astimezone(CT).strftime('%Y-%m-%d %H:%M'), 'days': lines,
            'full_days_ahead': full, 'booked_through': last,
            'approved_new_style_waiting': sorted(wait_new), 'approved_old_style_not_booked': sorted(wait_old),
            'old_style_booked_in_future': sorted(old_future), 'warnings': warnings, 'rule_breaks': broken,
            'ok': not broken}


def live_checks(root='.'):
    """2026-12-20: proof that the opening variety and the demand radar act in LIVE daily builds (tests write no history).
    Reads data/wb-history.json: the newest entries that a real build wrote (not seeded from a release)."""
    try: h = json.loads((Path(root) / 'data' / 'wb-history.json').read_text())
    except Exception as e: return ['live checks: history not readable (%s)' % str(e)[:60]]
    live = [e for e in h if isinstance(e, dict) and e.get('built_at')][-6:]
    if not live: return ['live checks: no daily build has written picked_by yet (first one expected Dec 21)']
    pats = [e.get('opening_pattern') or '?' for e in live]; by = [e.get('picked_by') or '?' for e in live]
    out = ['live checks (last %d daily builds): picked by %s | opening patterns %s' % (len(live), ', '.join(by), ', '.join(pats))]
    rep = [p for k, p in enumerate(pats) if p != '?' and p in pats[:k]]
    if rep: out.append('WARNING: opening pattern repeated in the last %d daily builds: %s' % (len(live), ', '.join(sorted(set(rep)))))
    return out


def main(root='.', out_json=None):
    cards = C.build(root); rep = report(cards, R.load())
    rep['live_checks'] = live_checks(root)
    print('SHELFMADE', 'OK' if rep['ok'] else 'RULE BROKEN', '| read', rep['read_at_chicago'], 'Chicago time')
    [print(' ', l) for l in rep['days']]
    print('  full days booked ahead (from tomorrow):', rep['full_days_ahead'], '| last booked day:', rep['booked_through'])
    print('  approved new-style videos waiting for a slot:', len(rep['approved_new_style_waiting']),
          ' '.join(rep['approved_new_style_waiting']))
    print('  approved old-style videos not booked (kept, parked by rule):', len(rep['approved_old_style_not_booked']))
    print('  old-style videos booked in the future:', len(rep['old_style_booked_in_future']))
    for l in rep.get('live_checks', []): print(' ', l)
    for w in rep['warnings']: print('  WARNING:', w)
    for b in rep['rule_breaks']: print('  BREAK:', b)
    if out_json: Path(out_json).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    return rep


if __name__ == '__main__':
    r = main(*sys.argv[1:3]); sys.exit(0 if r['ok'] else 1)
