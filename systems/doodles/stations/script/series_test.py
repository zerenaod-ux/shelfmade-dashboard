"""B2 series writer test (2026-12-20 11:00 PM CT): writes the three parts of one series with the LIVE writer prompt and rules
(storybook daily.py SYSTEM, PROMPT, valid()) plus the series notes, then a strict editor scores the run out of 10.
The switch in systems/doodles/rules.yml goes on only at 10/10 (owner rule: self-review to 10/10). Run by doodles-series-test.yml.
Prints SERIES TEST SCORE <n>/10 and writes series-test.json."""
import datetime, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'systems/doodles/stations/build/storybook')); sys.path.insert(0, str(Path(__file__).parent))
import daily, series
from systems.shared import ai

EDITOR = ('You are a strict comedy editor for a cartoon Shorts channel. Score honestly; 10 means you would post all three today '
          'with no changes. Anything weak, confusing, repeated or unfunny costs points.')


def run(seed='series-test'):
    rnd = random.Random(seed); place = rnd.choice(daily.PLACES); kind = rnd.choice(daily.KINDS)
    leo, mia = daily.OUTFITS['leo'][0], daily.OUTFITS['mia'][0]
    today = datetime.date.today(); sp = {'id': place, 'part': 1, 'of': 3, 'problem': None}; parts = []
    for n in (1, 2, 3):
        sp['part'] = n
        ask = daily.PROMPT.format(place=place, season=daily.season(today), leo=leo, mia=mia, kind=kind, recent='none yet' + series.writer_note(sp))
        s, why, fix = None, ['not written'], ''
        for _ in range(8):   # the live writer gets 8 tries (daily.py); 3 failed the first test on gemini-flash-lite
            try: s = ai.ask_json(daily.SYSTEM, ask + fix, label='doodles series part %d' % n, temperature=0.9)
            except Exception as e: why = [str(e)[:120]]; continue
            why = daily.valid(s)
            if not why: break
            print('part %d rewrite: %s' % (n, ', '.join(why)), flush=True); fix = daily.retry_note(s, why)   # 2026-12-21: same as the live writer
        if why: return {'score': 0, 'why': 'part %d failed the writer rules: %s' % (n, ', '.join(why)), 'parts': parts}
        if n == 1: sp['problem'] = str(s.get('problem') or kind)[:80]
        parts.append({'part': n, 'title': s['title'], 'lines': [x['say'] for x in s['shots']]})
        sp['prev'] = ' '.join(x['say'] for x in s['shots'])[:900]   # 2026-12-21: the next part sees this one (same as the live build)
    listing = '\n\n'.join('PART %d (%s): %s' % (p['part'], p['title'], ' / '.join(p['lines'])) for p in parts)
    j = ai.ask_json(EDITOR, 'A 3-part series of Leo and Mia Shorts in %s, running problem: %s. Each part ends with "Part N is next".\n\n%s\n\n'
                    'Check: each part works alone for a new viewer; the problem clearly escalates; part 3 pays it off; every part is '
                    'funny with a real twist; no contradictions. JSON: {"score": <1-10>, "weakest": "", "fix": ""}' % (place, sp['problem'], listing),
                    label='doodles series judge', temperature=0.2)
    return {'score': int(j.get('score', 0)), 'why': j.get('weakest', ''), 'fix': j.get('fix', ''), 'place': place, 'problem': sp['problem'], 'parts': parts, 'ai': ai.status()}


if __name__ == '__main__':
    r = run(sys.argv[1] if len(sys.argv) > 1 else 'series-test')
    Path('series-test.json').write_text(json.dumps(r, indent=1, ensure_ascii=False))
    print(json.dumps(r, indent=1, ensure_ascii=False)[:4000])
    print('SERIES TEST SCORE %d/10' % r['score'])
