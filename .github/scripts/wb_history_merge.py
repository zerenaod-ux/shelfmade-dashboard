"""Merge whiteboard topic history: append this job's new entries onto the latest list from master.
Usage: wb_history_merge.py BASE MINE TARGET
BASE = list at checkout, MINE = list after this job, TARGET = latest list from master (rewritten in place)."""
import json, sys

def load(path):
    try:
        data = json.load(open(path))
        return data if isinstance(data, list) else []
    except Exception:
        return []

OPEN_KEYS = ('opening_pattern', 'opening', 'opening_seeded')

def strip(e):
    return {k: v for k, v in e.items() if k not in OPEN_KEYS} if isinstance(e, dict) else e

def key(entry):
    return json.dumps(entry, sort_keys=True)

def merge(base, mine, latest):
    # 2026-12-20 BUG FIX. "What this job wrote" was found by comparing entries, so a book used a SECOND time (an entry
    # identical to an old one) counted as not new and was never recorded. The picker only looks at the last 30
    # entries, so every book older than that looked unused for ever and came back: "The Enchiridion" was built on
    # 2026-12-17 (gh661) and again on 2026-12-20 (gh693) with the same title; the list held 44 book entries for far
    # more builds. The list only ever grows at its end, so what this job wrote is simply everything after the base.
    # 2026-12-20: the Opening Lab writes 'opening_pattern' onto this build's entry. If it ever lands on an OLD entry
    # (same topic, no pattern yet), a plain compare would see that old entry as new and append it a second time.
    # So the prefix compare ignores the opening fields, and such an annotation is carried onto the latest list.
    if [strip(e) for e in mine[:len(base)]] == [strip(e) for e in base]:
        added = mine[len(base):]
        for i, e in enumerate(mine[:len(base)]):
            if isinstance(e, dict) and e.get('opening_pattern') and not (isinstance(base[i], dict) and base[i].get('opening_pattern')):
                for le in reversed(latest):
                    if strip(le) == strip(e) and not le.get('opening_pattern'):
                        le.update({k: v for k, v in e.items() if k in OPEN_KEYS}); break
    else:
        seen_base = {key(e) for e in base}
        added = [e for e in mine if key(e) not in seen_base]
    out = list(latest)
    have = {key(e) for e in out}
    for e in added:
        if out[-len(added):].count(e) < added.count(e):   # not already appended by a retry of this same job
            out.append(e)
    return out

if __name__ == "__main__":
    base, mine, target = sys.argv[1:4]
    merged = merge(load(base), load(mine), load(target))
    with open(target, "w") as f:
        json.dump(merged, f, indent=1, ensure_ascii=False)
    print("topic history entries:", len(merged))
