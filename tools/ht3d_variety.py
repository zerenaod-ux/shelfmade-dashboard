"""How It Ticks: every film must end differently and look different (owner, 2026-12-22 5:50 AM CT).

What he said after reviewing garage door, differential and pull starter: "the way it ended, because it's 'why this is
why' in 3 of them, and it's boring. It should be always creative, and it should be always different."

What was true (counted 2026-12-22): 18 of 45 scripts ended on the unfinished loop line "Which is why", and most of the
rest on "So every ...". It came from the build-style rule of 2026-12-16 (a loop ending that runs into the title). He had
already asked about it on 2026-12-19; nothing was changed then. This file is the change, and it is ENFORCED: the voice
step (tools/ht3d_voice.py), which every render passes, refuses a script that breaks it.

THE RULES, for the film about to be rendered, against the last films in data/howitticks/variety-ledger.json:
  1. The last line is a whole sentence (it ends with . ! or ?). No unfinished loop line.
  2. No "which is why", "that's why", "this is why", "that is why", "here's why", "and that's how", "this is how"
     anywhere in the last two sentences.
  3. The last sentence does not start with the same two words as any of the last 10 films.
  4. The script names how it lands, ending_type, one of ENDING_TYPES. Not the same type as the film before it, and a
     type at most 4 times in the last 10 films.
  5. "That's a ..." / "That's the ..." as the line that names the part: at most 3 of the last 10 films.
  6. The script names one visual_idea (motion_modal/scenes/ht3d_camplan.py IDEAS or SCENE_IDEAS). Not one of the last 5
     films' ideas, so any 6 films in a row all differ.
Opening rules are untouched (tools/ht3d_voice.py: no question opener, the surprising thing first).

Usage:  python tools/ht3d_variety.py check <topic>     exit 1 and say which rule is broken
        python tools/ht3d_variety.py record <topic>    add the film to the ledger (the render job does this after a film)
        python tools/ht3d_variety.py queue t1,t2,...   check a whole render order in advance, each against the ones before
"""
import json, re, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / 'data' / 'howitticks' / 'variety-ledger.json'
ENDING_TYPES = ('payoff_image', 'number', 'consequence', 'twist_back', 'notice_next_time', 'contrast')
BANNED = r"\b(which is why|that'?s why|this is why|that is why|here'?s why|and that'?s how|this is how|that'?s how)\b"
CAM_IDEAS = ('hero_orbit', 'macro_flyby', 'top_down', 'slow_motion', 'rack_focus', 'start_macro')
SCENE_IDEAS = ('xray', 'cutaway', 'exploded', 'trace_line', 'scale_comparison')


def sentences(script):
    text = ' '.join(str(b.get('say', '')) for b in script.get('beats', [])).replace('\u2019', "'")
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]


def key_of(sentence):
    return ' '.join(re.findall(r"[a-z0-9']+", sentence.lower().replace('-', ' '))[:2])


def facts(topic, script):
    s = sentences(script); last = s[-1] if s else ''
    return {'topic': topic, 'last': last, 'key': key_of(last), 'ending_type': script.get('ending_type'),
            'names_it': any(re.match(r"that'?s (a|an|the)\b", x, re.I) for x in s[-4:]),
            'visual_idea': script.get('visual_idea')}


def exempt(script):
    return bool(script.get('style_test')) or str(script.get('topic', '')).startswith('stage_')


def problems(topic, script, ledger):
    """Every broken rule, as plain sentences. `ledger` = earlier films, oldest first; this topic's own old rows are ignored."""
    if exempt(script): return []
    f = facts(topic, script); s = sentences(script); out = []
    before = [r for r in ledger if r.get('topic') != topic]; last10, last5 = before[-10:], before[-5:]
    if not f['last'] or f['last'][-1] not in '.!?':
        out.append('ENDING RULE 1: the last line is not a whole sentence ("%s").' % f['last'][-40:])
    m = re.search(BANNED, ' '.join(s[-2:]).replace('\u2019', "'"), re.I)
    if m: out.append('ENDING RULE 2: the ending says "%s". Land it another way.' % m.group(0))
    if f['key'] and f['key'] in [r.get('key') for r in last10]:
        out.append('ENDING RULE 3: the last sentence starts "%s", like one of the last 10 films.' % f['key'])
    if f['ending_type'] not in ENDING_TYPES:
        out.append('ENDING RULE 4: ending_type is missing or unknown (%r). Use one of: %s.' % (f['ending_type'], ', '.join(ENDING_TYPES)))
    else:
        if before and before[-1].get('ending_type') == f['ending_type']:
            out.append('ENDING RULE 4: the film before this one also lands with %s.' % f['ending_type'])
        if sum(1 for r in last10 if r.get('ending_type') == f['ending_type']) >= 4:
            out.append('ENDING RULE 4: %s was already used 4 times in the last 10 films.' % f['ending_type'])
    if f['names_it'] and sum(1 for r in last10 if r.get('names_it')) >= 3:
        out.append('ENDING RULE 5: "That\'s a ..." names the part again; 3 of the last 10 films already did. Name it another way.')
    if f['visual_idea'] not in CAM_IDEAS + SCENE_IDEAS:
        out.append('LOOK RULE 6: visual_idea is missing or unknown (%r). Use one of: %s.' % (f['visual_idea'], ', '.join(CAM_IDEAS + SCENE_IDEAS)))
    elif f['visual_idea'] in [r.get('visual_idea') for r in last5]:
        out.append('LOOK RULE 6: visual idea %s was used in one of the last 5 films.' % f['visual_idea'])
    return out


def load_ledger():
    try: return json.loads(LEDGER.read_text()).get('films', [])
    except (OSError, ValueError): return []


def load_script(topic):
    return json.loads((ROOT / 'scripts' / 'ht3d' / (topic + '.json')).read_text())


def check(topic):
    bad = problems(topic, load_script(topic), load_ledger())
    for b in bad: print(b)
    print('VARIETY', 'FAILED' if bad else 'ok', topic)
    return not bad


def record(topic):
    films = [r for r in load_ledger()]
    row = facts(topic, load_script(topic)); row['at'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    films.append(row)
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps({'note': 'How It Ticks films in render order, for tools/ht3d_variety.py. Never edit by hand.', 'films': films[-60:]}, indent=1) + '\n')
    print('VARIETY recorded', topic, '| ends:', row['last'][:70], '| type', row['ending_type'], '| idea', row['visual_idea'])
    return True


def queue(order):
    """Check a render order in advance: each film against the ledger plus the films before it in the order."""
    led = load_ledger(); ok = True
    for t in [x for x in order.split(',') if x]:
        sc = load_script(t); bad = problems(t, sc, led)
        for b in bad: print(t + ':', b)
        ok = ok and not bad
        led = [r for r in led if r.get('topic') != t] + [facts(t, sc)]
    print('VARIETY QUEUE', 'ok' if ok else 'FAILED')
    return ok


if __name__ == '__main__':
    cmd, arg = sys.argv[1], sys.argv[2]
    sys.exit(0 if {'check': check, 'record': record, 'queue': queue}[cmd](arg) else 1)
