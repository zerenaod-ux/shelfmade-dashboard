"""ShelfMade drawings: REPLAY the picture step on the 14 round-3 test Shorts and COUNT wrong pictures (2026-12-22, round 4).

  python tools/sm_see_replay.py            the round-3 pictures as built, and the new step with the recorded model answers
  python tools/sm_see_replay.py --model    the new step with the live free models (workflow sm-see-replay; prints the answers)

"Wrong picture" = a picture whose thing is not one of the things hand-labelled as right for that line
(systems/shelfmade/tests/fixtures/round3_lines.json, field 'ok'). Words, numbers, the opening book and nothing else are never wrong.
No video is built and nothing is posted."""
import copy, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'systems' / 'shelfmade' / 'stations' / 'script'), str(ROOT / 'systems' / 'shelfmade'), str(ROOT / 'systems' / 'shared')]
FIX = ROOT / 'systems' / 'shelfmade' / 'tests' / 'fixtures'


# Different drawings of the SAME thing (the old hand icons and their emoji twins), so the round-3 count is fair.
SAME = [{'hand:phone', 'emoji:📱'}, {'hand:gear', 'emoji:⚙'}, {'hand:storm', 'emoji:⛈'}, {'hand:sun', 'emoji:☀'}, {'hand:lock', 'emoji:🔒'}, {'hand:people', 'emoji:👥'},
        {'hand:money', 'emoji:💵', 'emoji:💰'}, {'hand:brain', 'emoji:🧠'}, {'hand:book', 'emoji:📖'}, {'hand:key', 'emoji:🔑'}, {'hand:heart', 'emoji:❤'}, {'hand:car', 'emoji:🚗'},
        {'hand:clock', 'emoji:⏰', 'emoji:🕰'}, {'hand:bag', 'emoji:🎒'}, {'emoji:👢', 'emoji:🥾'}, {'emoji:👁', 'emoji:👀'}, {'emoji:🌲', 'emoji:🌳'}, {'hand:house', 'emoji:🏠', 'emoji:🏡'},
        {'hand:hourglass', 'emoji:⏳', 'emoji:⌛'}, {'hand:target', 'emoji:🎯'}, {'hand:fire', 'emoji:🔥'}, {'hand:shield', 'emoji:🛡'}, {'hand:bulb', 'emoji:💡'}, {'hand:coin', 'emoji:🪙'}]


def okpics(ok, see):
    out = _okpics(ok, see)
    for grp in SAME:
        if out & grp: out |= grp
    return out


def _okpics(ok, see):
    out = set()
    for name in ok:
        pic, _ = see.lookup(name)
        if pic: out.add(pic.replace('\ufe0f', ''))
        ch = see.SYMBOLS.get(name)
        if ch: out.add(('emoji:' + ch).replace('\ufe0f', ''))
    return out


def pic_of(item):
    if not isinstance(item, dict) or item.get('kind') != 'icon': return None
    n = str(item.get('name') or '')
    return (n if n.startswith(('emoji:', 'line:')) else 'hand:' + n).replace('\ufe0f', '')


def judge_short(short, built, see):
    """built: the script after a picture step. Returns rows (line, drew, verdict)."""
    rows = []
    truth = [s for p in short['panels'] for s in p['sentences']]
    got = [s for p in built['panels'] for s in p['sentences']]
    for k, (t, g) in enumerate(zip(truth, got)):
        it = g.get('item') or {}
        pic = pic_of(it)
        if pic is None:
            v = 'number' if it.get('kind') == 'number' else ('words' if it.get('_plain') else 'note')
            if v in ('words', 'note') and t['ok'] and okpics(t['ok'], see): v += ' (a picture existed)'
            drew = str(it.get('text', ''))
        else:
            drew = pic + ' "' + str(it.get('label', '')) + '"'
            book = k == 0 and pic == 'emoji:📖' and bool(it.get('_locked'))     # the author's book opens a Short whose hook names no sure thing: true, never wrong
            v = 'book' if book else ('right' if pic in okpics(t['ok'], see) else 'WRONG')
        rows.append((t['say'], drew, v))
    return rows


def run(mode, ask=None, answers=None, show=True):
    import see
    data = json.loads((FIX / 'round3_lines.json').read_text())['shorts']
    tot = {'right': 0, 'WRONG': 0, 'words': 0, 'note': 0, 'number': 0, 'book': 0, 'missed': 0}
    rec = {}
    for sh in data:
        key = sh['run'] + '-' + sh['short']
        script = {'title': sh['title'], 'panels': [{'title': p['title'], 'sentences': [{'say': s['say'], 'item': dict(s['item'])} for s in p['sentences']]} for p in sh['panels']]}
        if mode == 'built':
            built = script
        else:
            if answers is not None:
                a = answers.get(key)
                f = (lambda system, user, a=a: a) if a else None
            else:
                def f(system, user, key=key):
                    got = ask(system, user); rec[key] = got; return got
            built = see.apply(copy.deepcopy(script), f)
        rows = judge_short(sh, built, see)
        if show: print('\n## %s  %s' % (key, sh['title']))
        for say, drew, v in rows:
            base = v.split(' (')[0]
            tot[base] = tot.get(base, 0) + 1
            if '(a picture existed)' in v: tot['missed'] += 1
            if show: print('  %-6s | %-34s | %s' % (base if base != 'WRONG' else 'WRONG', drew[:34], say[:86]))
    return tot, rec


if __name__ == '__main__':
    if '--model' in sys.argv:
        import lab_ask
        tot, rec = run('model', ask=lab_ask.make('see', 0.1, 3500))
        print('\nMODEL ANSWERS JSON'); print(json.dumps(rec, ensure_ascii=False))
        print('\nTOTAL live models:', json.dumps(tot)); print('MODELS', json.dumps(lab_ask.summary()))
    else:
        tot, _ = run('built')
        print('\nTOTAL round 3 as built:', json.dumps(tot))
        f = FIX / 'round3_see_answers.json'
        if f.exists():
            tot, _ = run('recorded', answers=json.loads(f.read_text())['answers'])
            print('\nTOTAL round 4 with the recorded model answers:', json.dumps(tot))
