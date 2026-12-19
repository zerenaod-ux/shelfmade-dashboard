"""How many MindLore story Shorts to build now? Inventory = YouTube posts approved-but-unsent + already scheduled in the future. Target 12 (~6 days at 2/day).
Prints a number 0..max. Lets the build workflow run several times a day (GitHub timers are late/skipped) without overbuilding."""
import json, sys, datetime
from pathlib import Path
brand = sys.argv[1] if len(sys.argv) > 1 else 'mindlore'; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 3; target = int(sys.argv[3]) if len(sys.argv) > 3 else 12
def jl(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return {}
sf = {'mindlore': 'state-mindlore.json', 'shelfmade': 'state.json'}[brand]; af = {'mindlore': 'approved-mindlore.json', 'shelfmade': 'approved.json'}[brand]
done = jl('publish/' + sf).get('done', {}); now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
# 2026-12-15 owner: old-style videos are only a BACKUP now, so the stock that stops new builds counts NEW-style (creative) videos only
ct = set(jl('data/%s/creative-titles.json' % brand) or []) if Path('data/%s/creative-titles.json' % brand).is_file() else set()
items = {i['id']: i for i in jl('publish/' + af).get('items', [])}
def creative(i): return bool(i) and (i.get('style') == 'creative' or str(i.get('title', '')).strip() in ct)
fut = sum(1 for k, v in done.items() if k.endswith('youtube') and v.get('due', '')[:19] > now and creative(items.get(k))) if brand == 'mindlore' else 0
wait = sum(1 for i in items.values() if i.get('platform') == 'youtube' and i['id'] not in done and creative(i))
# 2026-12-19: MindLore YouTube is booked through the YouTube API (data/mindlore/yt-api-state.json), not only Buffer. This gate read
# only the Buffer state, so on 2026-12-19 it counted 16 "waiting" when 2 were (the rest were already booked or parked by the API),
# said "inventory 24" and built nothing, while the real schedule held one Short a day on 9 of 11 days. Count both states, once each.
if brand == 'mindlore':
    api = jl('data/mindlore/yt-api-state.json'); ad = api.get('done', {}); gone = set(ad) | {k.split('@')[0] for k in api.get('parked', {})} | set(api.get('parked', {}))
    futk = {k for k, v in done.items() if k.endswith('youtube') and v.get('due', '')[:19] > now and creative(items.get(k))} | \
           {k for k, v in ad.items() if v.get('due', '')[:19] > now and creative(items.get(k))}
    fut = len(futk)
    wait = sum(1 for i in items.values() if i.get('platform') == 'youtube' and i['id'] not in done and i['id'] not in gone and creative(i))
inv = fut + wait; n = max(0, min(mx, target - inv)); print('inventory', inv, '(scheduled %d + waiting %d) -> build %d' % (fut, wait, n), file=sys.stderr); print(n)
