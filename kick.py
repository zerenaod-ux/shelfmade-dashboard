"""SELF-KICK: GitHub often delays or drops scheduled runs (seen: 2h25m late, whole hours skipped). review-publish runs every 30 min and does fire, so it calls this.
For each daily job: if its scheduled time + GRACE has passed today and NO run of that workflow exists since then (any event, any result), start it with workflow_dispatch.
2026-12-20: it now also has its OWN clock, kick-clock.yml (runs this every 20 minutes and restarts itself), because the carrier jobs' own timers were dropped for 6 hours (06:44 to 12:57 UTC) and the 08:23 UTC render started 4.5 hours late.
Never retries failures (a failed run still counts as 'ran'). Fails soft. Needs GH_TOKEN and permissions: actions: write."""
import json, subprocess, datetime, sys, time, random
GRACE = 100   # minutes: GitHub delays of ~2.5 h were observed; after that we start it ourselves
MAXLATE = 14 * 60
JOBS = [  # workflow file, hour UTC, minute, weekdays (Mon=0..Sun=6) or None=daily
    # 2026-12-19: the day's SECOND storybook build (owner: two Doodles a day) and the three once-a-day Shorts booking
    # safety runs were added on 2026-12-18 WITHOUT being listed here. Next morning GitHub's scheduler dropped hours of
    # timers (storybook 08:17 arrived at 14:12; the 11:25, 12:35 and 13:45 booking runs never fired at all), and
    # nothing kicked them because this list did not know they existed. Any new daily cron in this repo needs a line here.
    ('doodles-storybook.yml', 14, 17, None), ('yt-doodles-shorts.yml', 11, 25, None),
    ('morning-check.yml', 10, 52, None),   # 2026-12-19: owner asked 2026-12-16 for a check 'every morning at 6'. Its timer (4:52 AM CT) really ran at 10:58, 10:30 and 9:37 AM CT on Dec 17, 18, 19 and nothing restarted it.
    ('yt-mindlore-shorts.yml', 12, 35, None), ('yt-shelfmade-shorts.yml', 13, 45, None),
    ('radar.yml', 7, 7, None), ('doodles-storybook.yml', 8, 17, None),   # 2026-12-17: was doodles.yml (retired, disabled); the storybook timer was skipped Dec 16 and 7 h late Dec 17
    
    ('shelfmade-whiteboard.yml', 12, 10, None),   # mindlore-2d removed 2026-12-09: long MindLore videos paused (0-1 views each, docs/vidiq/mindlore-2026-12-09.md)
    ('analytics.yml', 13, 30, None), ('ml-scripts.yml', 7, 30, None), ('ml-scripts.yml', 13, 30, None), ('ml-scripts.yml', 19, 30, None), ('first-comment.yml', 16, 17, None), ('daily-summary.yml', 14, 25, None), ('mindlore-story-short.yml', 13, 40, None), ('learn.yml', 14, 12, (0, 3)), ('sys-shelfmade-leaving-map.yml', 16, 17, (0, 3)), ('sys-mindlore-leaving-map.yml', 16, 27, (0, 3)), ('sys-doodles-leaving-map.yml', 16, 47, (0, 3)), ('sys-mindlore-experiment.yml', 15, 53, (0, 3)), ('sys-doodles-experiment.yml', 15, 59, (0, 3)),
]
# 2026-12-19: jobs that run every few hours, not at one time of day. How It Ticks had no entry at all: its booking job
# ht-yt ran 3 to 4 times a day against 8 written (Dec 17 to 19), and the new Doodles status job missed its second
# timer run the day it was made.
# 2026-12-20: autopilot.yml ('23 */3') ran at 05:23, 12:41 and 19:25 UTC only (08:23 and 15:23 dropped), so approved-after-hold
# cards waited up to 7 hours and empty slots stayed empty. It is restarted when its newest run is over 200 minutes old. If the newest run (any result) is older than the gap, start one.
# 2026-12-20: review-publish added (it opens every review card; cron every 30 min). Its timer ran 18:49 UTC and then
# not for 50+ minutes, so Doodles build f447 (released 18:59 UTC) had no card and could not be approved or booked.
EVERY = [('needs-you.yml', 70), ('autopilot.yml', 200), ('ht-yt.yml', 240), ('sys-doodles-status.yml', 240), ('sys-shelfmade-status.yml', 240), ('sys-mindlore-status.yml', 240), ('sys-howitticks-status.yml', 240), ('ht3d-after.yml', 60), ('review-publish.yml', 75), ('yt-shelfmade-shorts.yml', 420), ('ai-quota.yml', 180), ('sm-fallback-revoice.yml', 240)]
  # workflow file, longest allowed gap in minutes
# 2026-12-20: ht3d-after.yml starts a How It Ticks film waiting its turn (data/howitticks/render-next.json); its timer is every 30 min.
JOBS += [('sys-shelfmade-experiment.yml', 15, 47, (0, 3))]   # 2026-12-20 ShelfMade A4 experiment readout, Mon and Thu
JOBS += [('fire-drill.yml', 15, 7, (6,))]   # 2026-12-20 E3 weekly fire drill, Sundays
JOBS += [('goal-tracker.yml', 11, 17, None)]   # 2026-12-20 E6
JOBS += [('ht3d-daily.yml', 8, 23, None), ('ht3d-daily.yml', 20, 23, None), ('ht-learn.yml', 1, 10, None)]


def kick_every(now):
    for wf, gap in EVERY:
        try:
            runs = json.loads(sh('gh', 'run', 'list', '--workflow', wf, '--limit', '3', '--json', 'createdAt,status').stdout or '[]')
            if not runs: continue                                   # never ran: a new file GitHub does not know yet; leave it
            newest = max(datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00')) for x in runs)
            late = (now - newest).total_seconds() / 60
            if late > gap: start(wf, now - datetime.timedelta(minutes=10), 'kicked: no run for %d min, limit %d' % (late, gap))
        except Exception as e:
            print('kick skipped', wf, str(e)[:100], flush=True)


def kick_on_approval(now):
    """2026-12-20 How It Ticks: a free YouTube slot (Dec 23 16:30 CT) stayed empty as a warning, because an approved film is
    only booked when ht-yt next runs (timer every 3 h, kick every 4 h). Now: when content-engine's review index (where an
    approval lands) changed after ht-yt last started, start ht-yt. ht-yt books the nearest free slot and does nothing if
    nothing waits, so an extra start is harmless."""
    try:
        c = json.loads(sh('gh', 'api', 'repos/zerenaod-ux/content-engine/commits?path=data/scenes/review/index.json&per_page=1').stdout or '[]')
        if not c: return
        changed = datetime.datetime.fromisoformat(c[0]['commit']['committer']['date'].replace('Z', '+00:00'))
        runs = json.loads(sh('gh', 'run', 'list', '--workflow', 'ht-yt.yml', '--limit', '3', '--json', 'createdAt,status').stdout or '[]')
        last = max((datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00')) for x in runs), default=None)
        busy = any(x['status'] in ('queued', 'in_progress', 'waiting', 'pending') for x in runs)
        if busy or (last and last >= changed): return
        start('ht-yt.yml', changed, 'kicked: approvals changed at %s, after the last booking run' % changed.strftime('%H:%M'))
    except Exception as e:
        print('kick skipped ht-yt on approval', str(e)[:100], flush=True)


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, timeout=60)
def start(wf, since, why):
    """NO_DOUBLE_START: four jobs run this kick at the same moment, and twice they all started the same workflow (doodles 2026-11-13 10:10, one copy got cancelled).
    So wait a random moment, look again, and only start it if nobody else has in the meantime."""
    time.sleep(random.uniform(5, 50))
    r = sh('gh', 'run', 'list', '--workflow', wf, '--limit', '10', '--json', 'createdAt,status')
    new = [x for x in json.loads(r.stdout or '[]') if datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00')) >= since and x['status'] in ('queued', 'in_progress', 'waiting', 'pending', 'requested')]
    if new and why != 'stuck': print('skip', wf, '- another kick already started it', flush=True); return
    if why == 'stuck' and [x for x in new if (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00'))).total_seconds() < 600]:
        print('skip', wf, '- a fresh run was just started', flush=True); return
    d = sh('gh', 'workflow', 'run', wf); print(why.upper(), wf, (d.stdout + d.stderr).strip()[:120], flush=True)

def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    kick_every(now)
    kick_on_approval(now)
    for wf, h, m, days in JOBS:
        try:
            if days is not None and now.weekday() not in days: continue
            due = now.replace(hour=h, minute=m, second=0, microsecond=0)
            late = (now - due).total_seconds() / 60
            if late < GRACE or late > MAXLATE: continue
            r = sh('gh', 'run', 'list', '--workflow', wf, '--limit', '10', '--json', 'createdAt,event,status,conclusion')
            runs = json.loads(r.stdout or '[]')
            since = due - datetime.timedelta(minutes=5)
            rs = [x for x in runs if datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00')) >= since]
            def age(x): return (now - datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00'))).total_seconds() / 60
            stuck = [x for x in rs if x['status'] == 'queued' and age(x) > 75]   # STUCK_QUEUE: GitHub sometimes leaves a run 'queued' for hours (seen 2026-11-11); start a fresh one
            alive = [x for x in rs if x['status'] == 'in_progress' or (x['status'] == 'queued' and age(x) <= 75) or x.get('conclusion') == 'success']
            if stuck and not alive:
                start(wf, since, 'stuck'); continue
            # 2026-12-19: a job with TWO timers a day (doodles-storybook 08:17 and 14:17). The morning run arrived 6 h late,
            # at 14:12, inside the afternoon timer's window, so it was counted as the afternoon run and the second build
            # was never started. Count runs since the FIRST timer against the number of timers already due.
            dues = sorted(now.replace(hour=h2, minute=m2, second=0, microsecond=0) for w2, h2, m2, d2 in JOBS if w2 == wf)
            n_due = sum(1 for d in dues if d <= due)
            if n_due > 1:
                first = dues[0] - datetime.timedelta(minutes=5)
                got = [x for x in runs if datetime.datetime.fromisoformat(x['createdAt'].replace('Z', '+00:00')) >= first
                       and (x['status'] in ('in_progress', 'queued') or x.get('conclusion') == 'success')]
                if len(got) < n_due:
                    start(wf, since, 'kicked: %d of %d runs today' % (len(got), n_due)); continue
            if rs:   # RETRY_ONCE: self-repair - if every run today failed and there is only one, try once more (never a third time)
                if len(rs) == 1 and rs[0]['status'] == 'completed' and rs[0]['conclusion'] == 'failure' and late >= 20:
                    start(wf, since, 'retried once')
                continue
            start(wf, since, 'kicked (late by %d min)' % late)
        except Exception as e:
            print('kick skipped', wf, str(e)[:100], flush=True)
if __name__ == '__main__':
    main()
