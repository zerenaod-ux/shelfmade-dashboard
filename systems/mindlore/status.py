"""Status and rule check for MindLore, from the cards and rules.yml (road plan step 0.7). Read-only: nothing posts from here.
Prints plain lines and writes status.json. Exit code 1 when a rule is broken, so the job goes red and is seen.
Rules checked: posts_per_day on today and tomorrow (Chicago), youtube_slots_chicago and new_style_only on every
future YouTube booking, and every problem on a card (both paths, two videos in one slot, the same title twice).
Usage: python systems/mindlore/status.py [repo_root] [out_json]"""
import json, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cards as C, rules as R
CT = C.CT


def report(cards, rules, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    need = int(rules.get('posts_per_day', 2)); slots = rules.get('youtube_slots_chicago') or []
    slots = slots if isinstance(slots, list) else [slots]
    new_only = str(rules.get('new_style_only', '')).lower() == 'true'
    per_day = {}; wait_new = wait_old = future_new = parked = 0; problems = []; old_future = []; off_slot = []
    for c in cards.values():
        for p in c['problems']:
            if p not in problems: problems.append(p)
        y = c['publish'].get('youtube')
        if not y: continue
        if y['state'] == 'parked': parked += 1
        if y['state'] == 'waiting':
            if c.get('style') == 'creative': wait_new += 1
            else: wait_old += 1
        if y.get('slot') and y['state'] in ('booked', 'public'):
            d = datetime.datetime.fromisoformat(y['slot'].replace('Z', '+00:00')).astimezone(CT)
            per_day.setdefault(d.date().isoformat(), []).append('%s %s %s (%s)' % (d.strftime('%H:%M'), c['id'], c['title'][:36], y.get('by', '?')))
            if y['state'] == 'booked':
                if c.get('style') == 'creative': future_new += 1
                else: old_future.append('%s old-style video %s is booked for %s Chicago by %s' % (c['id'], c['title'][:36], d.strftime('%Y-%m-%d %H:%M'), y.get('by', '?')))
                if slots and d.strftime('%H:%M') not in slots:
                    off_slot.append('%s is booked for %s Chicago, the YouTube slots are %s' % (c['id'], d.strftime('%Y-%m-%d %H:%M'), ' and '.join(slots)))
    today = now.astimezone(CT).date()
    days = [(today + datetime.timedelta(days=k)).isoformat() for k in range(0, 1 + int(rules.get('booked_ahead_days_min', 1)))]
    lines = []; broken = list(problems)
    for d in days:
        n = len(per_day.get(d, []))
        lines.append('%s: %d of %d YouTube posts  %s' % (d, n, need, '; '.join(sorted(per_day.get(d, [])))))
        if n < need: broken.append('%s has %d YouTube posts, the rule is %d a day' % (d, n, need))
    if new_only: broken += old_future
    broken += off_slot
    full = 0
    while len(per_day.get((today + datetime.timedelta(days=full + 1)).isoformat(), [])) >= need: full += 1
    last = max([d for d in per_day] or ['none'])
    ahead = (datetime.date.fromisoformat(last) - today).days if last != 'none' else 0
    target = int(rules.get('stock_target', 12))
    return {'system': 'mindlore', 'read_at': now.strftime('%Y-%m-%dT%H:%MZ'), 'days': lines, 'booked_through': last,
            'days_ahead': max(0, ahead), 'full_days_in_a_row_from_tomorrow': full,
            'future_youtube_bookings': future_new + len(old_future), 'old_style_booked_in_future': old_future,
            'approved_waiting_for_a_slot': wait_new, 'old_style_approved_kept_off': wait_old, 'parked_on_youtube': parked,
            'stock': future_new + wait_new, 'stock_target': target, 'rule_breaks': broken, 'ok': not broken}


def main(root='.', out_json=None):
    cards = C.build(root); rep = report(cards, R.load())
    print('MINDLORE', 'OK' if rep['ok'] else 'RULE BROKEN', '| read', rep['read_at'], '| cards', len(cards))
    [print(' ', l) for l in rep['days']]
    print('  booked through %s | %d days ahead | %d full days in a row from tomorrow | %d future YouTube bookings'
          % (rep['booked_through'], rep['days_ahead'], rep['full_days_in_a_row_from_tomorrow'], rep['future_youtube_bookings']))
    print('  approved and waiting for a slot: %d | stock %d (the builder stops at %d) | old style booked in the future: %d'
          % (rep['approved_waiting_for_a_slot'], rep['stock'], rep['stock_target'], len(rep['old_style_booked_in_future'])))
    print('  parked on YouTube: %d | old style approved and kept off the schedule: %d' % (rep['parked_on_youtube'], rep['old_style_approved_kept_off']))
    for b in rep['rule_breaks']: print('  BREAK:', b)
    # 2026-12-21 3:10 PM CT: the viewer-test bank watches itself (stations/script/viewer_test.py left()). One line here; the
    # words "VIEWER TEST BANK LOW" are a FLAG on the studio status page (studio-private tools/status_now.py) under 4 unused.
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent / 'stations/script')); import viewer_test as VT
        hf = Path(root) / 'data/mindlore/story-shorts.json'   # the same history story_short.py pick() reads
        lf = VT.left(json.loads(hf.read_text()).get('items', []) if hf.is_file() else []); rep['viewer_test_bank'] = dict(lf, mode=VT.mode())
        print('  viewer-test bank: %d unused of %d (source-checked %d%s) | switch %s%s' % (lf['unused'], lf['bank'], lf['checked_ok'],
              ', not checked yet: ' + ', '.join(lf['not_checked_yet']) if lf['not_checked_yet'] else '', VT.mode(),
              ' | VIEWER TEST BANK LOW: write more effects' if VT.mode() != 'off' and lf['unused'] < 4 else ''))
    except Exception as e:
        print('  viewer-test bank: could not be read (%s)' % str(e)[:60])
    if out_json: Path(out_json).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    return rep


if __name__ == '__main__':
    r = main(*sys.argv[1:3]); sys.exit(0 if r['ok'] else 1)
