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
    seen_base = {key(e) for e in base}
    added = [e for e in mine if key(e) not in seen_base]   # what this job wrote
    out = list(latest)
    have = {key(e) for e in out}
    for e in added:
        if key(e) not in have:
            out.append(e); have.add(key(e))
    return out

if __name__ == "__main__":
    base, mine, target = sys.argv[1:4]
    merged = merge(load(base), load(mine), load(target))
    with open(target, "w") as f:
        json.dump(merged, f, indent=1, ensure_ascii=False)
    print("topic history entries:", len(merged))
