"""OPENING LAB for How It Ticks (studio idea A1, built 2026-12-20).

For one script it writes five different openings for the FIRST line (a living moment, a question, a mistake,
a surprise, the payoff first), then a separate strict judge scores all five and the opening the script has today.
Why: on How It Ticks the Shorts that kept 41 to 53% of viewers got about 1,000 views; those that kept 37% or less
got 3 to 157 (metric: "stayed to watch" percent and views, YouTube Studio, read 2026-12-19).

Usage: python systems/howitticks/stations/script/opening_lab.py scripts/ht3d/<topic>.json [out.json]
Needs GEMINI_API_KEY (the free key already in the repo secrets). Without it, or when no model answers, it reports
"skipped" and blocks nothing.
2026-12-20 BLIND JUDGE: the judge is never told which line is today's, sees the lines in random order, and judges twice
(second pass reversed); the score is the average (see judge_blind). `opening_lab.py blind out.json scripts...` compares
the old and new first line of scripts that carry an opening_lab note.
REPORT ONLY: it changes no script. Rules it must keep (rules.yml): the opening stays true to the script, shows no
person or hand (the picture has none), and stays within 3 words of the old first line so the film length holds."""
import json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

TYPES = ('living moment', 'question', 'mistake', 'surprise', 'payoff first')
WRITE = ("You write the first spoken line of a 45 second YouTube Short on the channel 'How It Ticks' (how everyday machines "
         "work, 3D animation, no people on screen). Title: {title!r}. The script, line by line: {lines!r}. "
         "The first line today is: {first!r} ({n} words). Write five NEW first lines, one of each type, in this order: "
         "living moment (drop the viewer into a real moment with the object), question (a question the viewer cannot "
         "answer), mistake (what most people wrongly believe), surprise (the strangest true fact in THIS script), "
         "payoff first (show the result first, then promise the how). Rules: each {lo} to {hi} words; plain words a "
         "10 year old knows; only facts that are in the script; it must lead into the second line; do not mention a hand, "
         "a finger or a person doing something on screen. Answer JSON only: "
         "{{\"openings\": [{{\"type\": \"...\", \"line\": \"...\"}}, ... five items]}}")
JUDGE = ("You are a stranger scrolling YouTube Shorts on a phone. A 3D video about an everyday object starts and a voice says "
         "ONE of these first lines. Title: {title!r}. For each line, would you keep watching? Be strict; most Shorts are "
         "swiped in two seconds. Lines: {cands!r}. Answer JSON only: {{\"scores\": [{{\"n\": line number starting at 1, "
         "\"score\": 1 to 10, \"why\": \"one short line\"}}, ...]}}")


def models(key):
    """Asks the service which models this key can use (a fixed list ended on a dead model name on 2026-12-19)."""
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
        ms = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=60)).get('models', [])
              if 'generateContent' in m.get('supportedGenerationMethods', [])]
        fl = [m for m in ms if 'flash' in m and not any(x in m for x in ('image', 'tts', 'audio', 'live', 'embedding', 'thinking'))]
        fl.sort(key=lambda m: ('latest' not in m, 'lite' in m, 'preview' in m or 'exp' in m, [-int(x) for x in re.findall(r'\d+', m)[:2]] or [0]))
        if fl: return fl[:3]
    except Exception as e:
        print('OPENING LAB could not list models:', str(e)[:100])
    return ['gemini-flash-latest', 'gemini-2.5-flash', 'gemini-2.5-flash-lite']


def ask(prompt, key, temperature):
    body = json.dumps({'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                       'generationConfig': {'temperature': temperature, 'responseMimeType': 'application/json'}}).encode()
    errs = []
    for model in models(key):
        for attempt in range(2):
            try:
                req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                             {'Content-Type': 'application/json', 'x-goog-api-key': key})
                d = json.load(urllib.request.urlopen(req, timeout=45))
                t = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'])
                return json.loads(re.search(r'\{.*\}', t, re.S).group(0)), model
            except urllib.error.HTTPError as e:
                errs.append('%s HTTP %s' % (model, e.code))
                if e.code in (400, 403, 404, 429): break                 # 429 = this model's free quota is used up; go to the next model
                time.sleep(6 * (attempt + 1))
            except Exception as e:
                errs.append('%s %s' % (model, str(e)[:80])); time.sleep(4)
    print('OPENING LAB model errors:', ' || '.join(errs)[:800])
    # 2026-12-20: Gemini's free quota answered only ONE of the two blind passes, and 3 of 5 scripts got no score at all
    # (lab runs 50638976633 and 50670626029: HTTP 429). So when every Gemini model fails, ask the free fallback models
    # in llm.py (Groq, Cerebras, OpenRouter, Mistral, then keyless) before giving up.
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
        import llm
        return llm.json_call('', prompt, temperature=temperature, max_tokens=2000), 'fallback'
    except Exception as e:
        print('OPENING LAB fallback failed:', str(e)[:200])
    return None, None


PEOPLE = re.compile(r'\b(hands?|fingers?|thumbs?|palms?)\b', re.I)


def keep(line, n):
    """The rules an opening must pass before it may be judged: length near the old line, no hand words."""
    w = len(line.split())
    return abs(w - n) <= 3 and not PEOPLE.search(line)


def judge_blind(cands, title, key, ask_fn=None, seed=None):
    """BLIND JUDGE (2026-12-20). The first version always showed today's line as line 1 and the lab's own lines after it.
    Measured 2026-12-20 (judge score 1 to 10, Gemini flash): the same line scored 8 when shown among the lab's lines and
    3 when shown as line 1 'current'. So: the judge never learns which line is today's, sees the lines in a random
    order, and judges twice, the second time in reverse order; a line's score is the average of the two passes.
    Writes c['score'] (average), c['scores'] (both passes) and c['why']. Returns the judge model, or None."""
    import random
    ask_fn = ask_fn or ask
    rnd = random.Random(seed)
    order = list(range(len(cands))); rnd.shuffle(order)
    model = None; got = {i: [] for i in range(len(cands))}
    for k, perm in enumerate((order, order[::-1])):
        if k and ask_fn is ask: time.sleep(20)   # 2026-12-20: the second pass hit the per-minute quota when sent at once
        j, jm = ask_fn(JUDGE.format(title=title, cands=[cands[i]['line'] for i in perm]), key, 0)
        if not j: continue
        if isinstance(j, list): j = {'scores': j}   # 2026-12-20: a fallback model answered a bare JSON list (run 50685850177)
        model = model or jm
        for s in j.get('scores') or []:
            try:
                i = perm[int(s['n']) - 1]; got[i].append(int(s['score']))
                cands[i].setdefault('why', str(s.get('why', ''))[:160])
            except Exception: pass
    for i, c in enumerate(cands):
        if got[i]: c['scores'] = got[i]; c['score'] = round(sum(got[i]) / len(got[i]), 1)
    return model if any(got.values()) else None


def lab(script, key):
    beats = script.get('beats') or []
    if not beats: return {'skipped': 'script has no beats'}
    first = str(beats[0].get('say', '')); n = len(first.split())
    if not key: return {'skipped': 'no GEMINI_API_KEY', 'current': first}
    title = script.get('title', '')
    w, model = ask(WRITE.format(title=title, lines=[b.get('say', '') for b in beats], first=first, n=n, lo=max(6, n - 3), hi=n + 3), key, 0.9)
    if not w: return {'skipped': 'no model answered (writer)', 'current': first}
    cands = [{'type': 'current', 'line': first}]
    dropped = []
    for o in (w.get('openings') or [])[:5]:
        line = ' '.join(str(o.get('line', '')).split())
        (cands if keep(line, n) else dropped).append({'type': str(o.get('type', ''))[:20], 'line': line})
    jm = judge_blind(cands, title, key)
    if not jm: return {'skipped': 'no model answered (judge)', 'current': first, 'openings': cands}
    ranked = sorted(cands, key=lambda c: -c.get('score', 0))
    return {'topic': script.get('topic'), 'title': title, 'current': first, 'current_score': cands[0].get('score'),
            'best': ranked[0], 'openings': cands, 'dropped_by_rules': dropped, 'writer_model': model, 'judge_model': jm,
            'report_only': True}


def main(path, out=None):
    res = lab(json.loads(Path(path).read_text()), os.environ.get('GEMINI_API_KEY', '').strip())
    print('OPENING LAB', json.dumps(res, ensure_ascii=False))
    if out: Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    return res


def blind_check(paths, out=None):
    """Old first line against the new one, judged blind (the judge does not know which is which), for every script that
    carries an 'opening_lab' note (old_first_line, new_first_line). Report only."""
    key = os.environ.get('GEMINI_API_KEY', '').strip(); rows = []
    for path in paths:
        s = json.loads(Path(path).read_text()); n = s.get('opening_lab') or {}
        if not (n.get('old_first_line') and n.get('new_first_line')): continue
        cands = [{'type': 'old', 'line': n['old_first_line']}, {'type': 'new', 'line': n['new_first_line']}]
        jm = judge_blind(cands, s.get('title', ''), key) if key else None
        rows.append({'topic': s.get('topic'), 'old': cands[0], 'new': cands[1], 'judge_model': jm})
        print('BLIND CHECK', json.dumps(rows[-1], ensure_ascii=False), flush=True); time.sleep(4)
    if out: Path(out).write_text(json.dumps(rows, indent=1, ensure_ascii=False) + '\n')
    return rows


if __name__ == '__main__':
    if sys.argv[1:2] == ['blind']: blind_check(sys.argv[3:], sys.argv[2])
    else: main(*sys.argv[1:3])
