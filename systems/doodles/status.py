"""Status line and rule check for Animation Doodles, from the cards and rules.yml (road plan step 0.7).
Prints plain lines and writes status.json. Exit code 1 when a rule is broken, so the job goes red and is seen.
Usage: python systems/doodles/status.py [repo_root] [out_json]"""
import json, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cards as C, rules as R
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo('America/Chicago')
except Exception:
    CT = datetime.timezone(datetime.timedelta(hours=-6))


def report(cards, rules, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    per_day = {}; waiting = 0; held = 0; problems = []
    for c in cards.values():
        problems += c['problems']
        y = c['publish'].get('youtube')
        if not y: continue
        if y['state'] == 'waiting': waiting += 1
        if y['state'] == 'held': held += 1
        if y.get('slot') and y['state'] in ('booked', 'public'):
            d = datetime.datetime.fromisoformat(y['slot'].replace('Z', '+00:00')).astimezone(CT)
            per_day.setdefault(d.date().isoformat(), []).append(d.strftime('%H:%M') + ' ' + c['title'][:40])
    today = now.astimezone(CT).date(); need = int(rules.get('posts_per_day', 2))
    days = [(today + datetime.timedelta(days=k)).isoformat() for k in range(0, 1 + int(rules.get('booked_ahead_days_min', 1)))]
    lines = []; broken = list(problems)
    for d in days:
        n = len(per_day.get(d, []))
        lines.append('%s: %d of %d YouTube posts  %s' % (d, n, need, '; '.join(sorted(per_day.get(d, [])))))
        if n < need: broken.append('%s has %d YouTube posts, the rule is %d a day' % (d, n, need))
    last = max([d for d in per_day] or ['none'])
    out = {'system': 'doodles', 'read_at': now.strftime('%Y-%m-%dT%H:%MZ'), 'days': lines, 'booked_through': last,
           'approved_waiting_for_a_slot': waiting, 'held_as_a_repeat': held, 'rule_breaks': broken, 'ok': not broken}
    return out


def main(root='.', out_json=None):
    cards = C.build(root); rep = report(cards, R.load())
    print('DOODLES', 'OK' if rep['ok'] else 'RULE BROKEN'); [print(' ', l) for l in rep['days']]
    print('  booked through', rep['booked_through'], '| approved and waiting for a slot:', rep['approved_waiting_for_a_slot'],
          '| held as a repeat (booked later by itself):', rep['held_as_a_repeat'])
    for b in rep['rule_breaks']: print('  BREAK:', b)
    if out_json: Path(out_json).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    return rep


if __name__ == '__main__':
    r = main(*sys.argv[1:3]); sys.exit(0 if r['ok'] else 1)
