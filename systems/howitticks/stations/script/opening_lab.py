"""OPENING LAB for How It Ticks (studio idea A1, built 2026-12-20).

For one script it writes five different openings for the FIRST line (a living moment, a question, a mistake,
a surprise, the payoff first), then a separate strict judge scores all five and the opening the script has today.
Why: on How It Ticks the Shorts that kept 41 to 53% of viewers got about 1,000 views; those that kept 37% or less
got 3 to 157 (metric: "stayed to watch" percent and views, YouTube Studio, read 2026-12-19).

Usage: python systems/howitticks/stations/script/opening_lab.py scripts/ht3d/<topic>.json [out.json]
Needs GEMINI_API_KEY (the free key already in the repo secrets). Without it, or when no model answers, it reports
"skipped" and blocks nothing.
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
    return None, None


PEOPLE = re.compile(r'\b(hands?|fingers?|thumbs?|palms?)\b', re.I)


def keep(line, n):
    """The rules an opening must pass before it may be judged: length near the old line, no hand words."""
    w = len(line.split())
    return abs(w - n) <= 3 and not PEOPLE.search(line)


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
    j, jm = ask(JUDGE.format(title=title, cands=[c['line'] for c in cands]), key, 0)
    if not j: return {'skipped': 'no model answered (judge)', 'current': first, 'openings': cands}
    for s in j.get('scores') or []:
        try: c = cands[int(s['n']) - 1]; c['score'] = int(s['score']); c['why'] = str(s.get('why', ''))[:160]
        except Exception: pass
    ranked = sorted(cands, key=lambda c: -c.get('score', 0))
    return {'topic': script.get('topic'), 'title': title, 'current': first, 'current_score': cands[0].get('score'),
            'best': ranked[0], 'openings': cands, 'dropped_by_rules': dropped, 'writer_model': model, 'judge_model': jm,
            'report_only': True}


def main(path, out=None):
    res = lab(json.loads(Path(path).read_text()), os.environ.get('GEMINI_API_KEY', '').strip())
    print('OPENING LAB', json.dumps(res, ensure_ascii=False))
    if out: Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    return res


if __name__ == '__main__':
    main(*sys.argv[1:3])
