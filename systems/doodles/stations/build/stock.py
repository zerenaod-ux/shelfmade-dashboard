"""STOCK KEEPER for Animation Doodles (2026-12-20). Decides whether one more video must be built NOW.

Why: the builder made 2 videos a day and the channel posts 2 a day, so the stock never grew past about one day. One late
build (2026-12-20: the 2:17 AM CT build started 6:52 AM CT) left the next day with 1 of 2 YouTube posts and the status
job red. Metric: number of BOOKED YouTube posts per Chicago day, read from the cards.

Rule (systems/doodles/rules.yml): keep stock_days_target days booked at posts_per_day. Counted as already on the way:
approved videos waiting for a slot, open review cards, builds running or queued, builds finished in the last 90 minutes.
Never more than builds_per_day_max builds in one UTC day, and no extra build when the builder has used more than
gpu_hours_7d_max Kaggle GPU hours this week (since 2026-12-26 Kaggle's own counter; before, the build job's run time,
which read 73 h on Dec 26 when Kaggle said 5.5 h and stopped every build).

Usage: python stock.py [repo_root]   env: OPEN_CARDS, ACTIVE_BUILDS, RECENT_DONE, BUILDS_TODAY, HOURS_7D
Prints the reasoning and a last line BUILD=1 or BUILD=0."""
import datetime, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import cards as C, rules as R
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo('America/Chicago')
except Exception:
    CT = datetime.timezone(datetime.timedelta(hours=-6))


def decide(cards, rules, now, open_cards=0, active=0, recent_done=0, builds_today=0, hours_7d=0.0):
    per_day = int(rules.get('posts_per_day', 2)); target = int(rules.get('stock_days_target', 3))
    slots = rules.get('youtube_slots_chicago') or ['12:00', '21:00']
    if isinstance(slots, str): slots = [slots]
    local = now.astimezone(CT); booked = {}; waiting = 0
    for c in cards.values():
        y = c['publish'].get('youtube')
        if not y: continue
        if y['state'] == 'waiting': waiting += 1
        if y.get('slot') and y['state'] in ('booked', 'public'):
            d = datetime.datetime.fromisoformat(y['slot'].replace('Z', '+00:00')).astimezone(CT)
            if d > local: booked[d.date()] = booked.get(d.date(), 0) + 1
    empty = 0; lines = []
    for k in range(0, target + 1):
        day = local.date() + datetime.timedelta(days=k)
        left = per_day if k else sum(1 for s in slots[:per_day] if local.strftime('%H:%M') < s)   # today: only slots still ahead
        miss = max(0, left - booked.get(day, 0)); empty += miss
        lines.append('%s: %d booked ahead, %d empty' % (day.isoformat(), booked.get(day, 0), miss))
    on_the_way = waiting + active + max(open_cards, recent_done)
    why = 'empty slots through day +%d: %d | on the way: %d (waiting %d, review cards %d, builds running %d, just finished %d)' % (
        target, empty, on_the_way, waiting, open_cards, active, recent_done)
    build = empty > on_the_way
    if build and builds_today >= int(rules.get('builds_per_day_max', 5)):
        build = False; why += ' | NOT building: %d builds today is the day limit' % builds_today
    if build and hours_7d > float(rules.get('gpu_hours_7d_max', 24)):
        # 2026-12-26: hours_7d is Kaggle's own weekly GPU counter now (sys-doodles-status.yml), not the build job's run time
        build = False; why += ' | NOT building: %.1f Kaggle GPU hours used this week is over the limit' % hours_7d
    return build, lines, why


def main(root='.'):
    e = lambda k: float(os.environ.get(k) or 0)
    build, lines, why = decide(C.build(root), R.load(), datetime.datetime.now(datetime.timezone.utc), int(e('OPEN_CARDS')),
                               int(e('ACTIVE_BUILDS')), int(e('RECENT_DONE')), int(e('BUILDS_TODAY')), e('HOURS_7D'))
    print('DOODLES STOCK'); [print(' ', l) for l in lines]; print(' ', why); print('BUILD=%d' % build)
    return build


if __name__ == '__main__':
    main(*sys.argv[1:2])
