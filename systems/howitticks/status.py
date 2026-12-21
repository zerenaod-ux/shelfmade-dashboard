"""Status and rule check for How It Ticks, from the cards and rules.yml (road plan step 0.7).
Prints plain lines and writes status.json. Exit code 1 when today or tomorrow (Chicago time) has fewer YouTube Shorts
than the rule, so the job goes red and is seen. Every other finding is printed as a WARNING and does not turn it red.
A mirror only: nothing renders, books or posts from here.
Usage: python systems/howitticks/status.py [repo_root] [ce_dir] [out_json]
  ce_dir = a folder holding the five content-engine record files under their own paths (see cards.py)."""
import json, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cards as C, rules as R
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo('America/Chicago')
except Exception:
    CT = datetime.timezone(datetime.timedelta(hours=-6))


def local(due):
    return datetime.datetime.fromisoformat(due.replace('Z', '+00:00')).astimezone(CT)


def report(cards, rules, now=None, slots=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    need = int(rules.get('youtube_posts_per_day', 2)); times = rules.get('youtube_slots_chicago', [])
    per_day, full_day, warnings = {}, {}, []
    waiting = stuck = old_voice = 0; ahead = {'instagram': 0, 'tiktok': 0}
    for c in cards.values():
        warnings += ['%s (%s): %s' % (c['id'], c['title'][:40], p) for p in c['problems']]
        b = c['build']
        if b['queue'] == 'waiting_for_render': waiting += 1
        if b['queue'] == 'problem': stuck += 1
        wmax = int(rules.get('script_words_max', 0))
        if wmax and b['queue'] != 'delivered' and (b.get('script_words') or 0) > wmax:
            warnings.append('%s: script has %d spoken words, the rule is at most %d' % (c['id'], b['script_words'], wmax))
        y = c['publish']['youtube']
        if y['booked'] and y['slot']:
            d = local(y['slot'])
            (full_day if c['kind'] == 'full' else per_day).setdefault(d.date().isoformat(), []).append(d.strftime('%H:%M') + ' ' + c['title'][:40])
            if c['kind'] == 'short' and times and d.strftime('%H:%M') not in times:
                if not y['public']: warnings.append('%s: YouTube slot %s is not one of %s' % (c['id'], d.strftime('%H:%M'), ', '.join(times)))
            if not y['public'] and y.get('voice') != 'andrew': old_voice += 1   # 2026-12-21: not Andrew (was: not Bella)
        for plat in ahead:
            p = c['publish'][plat]
            if p['booked'] and not p['public']: ahead[plat] += 1
    today = now.astimezone(CT).date()
    days = [(today + datetime.timedelta(days=k)).isoformat() for k in range(int(rules.get('status_days', 4)))]
    lines, broken = [], []
    for k, d in enumerate(days):
        n = len(per_day.get(d, []))
        lines.append('%s: %d of %d YouTube Shorts  %s' % (d, n, need, '; '.join(sorted(per_day.get(d, [])))))
        if n < need:
            text = '%s has %d YouTube Shorts, the rule is %d a day' % (d, n, need)
            (broken if k < int(rules.get('red_days', 2)) else warnings).append(text)
        if n > need: warnings.append('%s has %d YouTube Shorts, the rule is %d a day' % (d, n, need))
    last = max([d for d in per_day] or [''])
    days_ahead = (datetime.date.fromisoformat(last) - today).days if last else 0
    row = 0
    while len(per_day.get((today + datetime.timedelta(days=row)).isoformat(), [])) >= need: row += 1
    limit = (slots or {}).get('buffer_queue_limit')
    return {'system': 'howitticks', 'read_at': now.strftime('%Y-%m-%dT%H:%MZ'), 'days': lines,
            'booked_through': last or 'none', 'days_booked_ahead': max(days_ahead, 0), 'full_days_in_a_row_from_today': row,
            'full_videos_booked': {d: v for d, v in sorted(full_day.items()) if d >= days[0]},
            'films_waiting_for_a_render': waiting, 'films_stuck_with_a_problem': stuck, 'future_youtube_bookings_in_old_voice': old_voice,
            'buffer_booked_ahead': dict(ahead, limit=limit), 'cards': len(cards),
            'rule_breaks': broken, 'warnings': warnings, 'ok': not broken}


def main(root='.', ce='ce', out_json=None):
    rules = R.load(); cards = C.build(root, ce, rules=rules)
    rep = report(cards, rules, slots=C.need(Path(ce) / 'posting-slots.json'))
    print('HOW IT TICKS', 'OK' if rep['ok'] else 'RULE BROKEN', '| read', rep['read_at'], '| cards', rep['cards'])
    [print(' ', l) for l in rep['days']]
    print('  booked through %s: %d days ahead, %d full days in a row from today' % (rep['booked_through'], rep['days_booked_ahead'], rep['full_days_in_a_row_from_today']))
    print('  films waiting for a render: %d | stuck with a problem: %d | future YouTube bookings not in Andrew: %d'
          % (rep['films_waiting_for_a_render'], rep['films_stuck_with_a_problem'], rep['future_youtube_bookings_in_old_voice']))
    b = rep['buffer_booked_ahead']
    print('  Buffer booked ahead: Instagram %d, TikTok %d (limit %s each)' % (b['instagram'], b['tiktok'], b['limit']))
    for d, v in rep['full_videos_booked'].items(): print('  full video %s: %s' % (d, '; '.join(v)))
    for x in rep['rule_breaks']: print('  BREAK:', x)
    for x in rep['warnings']: print('  WARNING:', x)
    if out_json: Path(out_json).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    return rep


if __name__ == '__main__':
    r = main(*sys.argv[1:4]); sys.exit(0 if r['ok'] else 1)
