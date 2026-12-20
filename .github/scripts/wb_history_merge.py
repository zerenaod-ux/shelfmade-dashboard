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

def key(entry):
    return json.dumps(entry, sort_keys=True)

def merge(base, mine, latest):
    # 2026-12-20 BUG FIX. "What this job wrote" was found by comparing entries, so a book used a SECOND time (an entry
    # identical to an old one) counted as not new and was never recorded. The picker only looks at the last 30
    # entries, so every book older than that looked unused for ever and came back: "The Enchiridion" was built on
    # 2026-12-17 (gh661) and again on 2026-12-20 (gh693) with the same title; the list held 44 book entries for far
    # more builds. The list only ever grows at its end, so what this job wrote is simply everything after the base.
    if mine[:len(base)] == base:
        added = mine[len(base):]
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
