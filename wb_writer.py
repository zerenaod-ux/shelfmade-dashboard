"""Topic-explainer script writer for the one-canvas whiteboard look (free AI via llm.json_call, with strict checks).
Shape (measured from the reference channel, see notes): story hook with numbers -> one recurring symbol -> thesis line ->
a real-life analogy every 40-60 s -> feeling payoff -> direct order -> source credit -> next-video line.
Output: {'title':..., 'panels':[{'title','tag','sentences':[{'say','item'|None}]}]}; item anchors are checked words from the sentence."""
import re, json, os
from wb_icons import NAMES

SYSTEM = 'You write spoken explainer scripts that are drawn on a whiteboard. Return ONLY JSON.'
STYLE = ('Voice: an energetic, warm friend talking to ONE person, spoken English with contractions (you\'re, it\'s, don\'t), plain everyday words, short punchy sentences (7-16 words), '
         'concrete numbers and real-life pictures. Mix it up like real speech: a surprising fact, a direct question to the viewer, an exclamation when something is shocking, '
         'a short reaction in your own fresh words (never the stock lines "Wild, right?" or "Here\'s the crazy part.": they were copied word for word into Short after Short, Dec 20), and clear orders or suggestions ("Do this today.", "Try this tonight."). '
         'No greetings, no "in this video", no filler. One recurring symbol that returns several times. '
         'TRUTH RULE: only facts you are sure are real; round numbers; never invent statistics, studies, quotes or experts; if unsure, say it in a general way or use a clearly imaginary example ("picture 1,000 emails"). ')
ICON_LIST = ', '.join(NAMES)
import os as _os



def short_tag(tag):
    """Round 13 (Dec 14 test showed "12 cooki"): a tag is never cut inside a word. Keep whole words up to 10 letters;
    a long tag that starts with a number keeps just the number; otherwise no tag (the room badge says Level N)."""
    if not tag: return None
    t = ' '.join(str(tag).split())
    if not t or t.lower() in ('null', 'none'): return None
    if len(t) <= 10: return t
    w = t.split()
    if w[0][:1].isdigit() and len(w[0]) <= 10: return w[0]
    out = ''
    for x in w:
        if len((out + ' ' + x).strip()) > 10: break
        out = (out + ' ' + x).strip()
    return out or None

def book_mode():
    """vidIQ 2026-12-09 (docs/vidiq/shelfmade-2026-12-09.md): every ShelfMade winner was a bold line from a classic book, 19-26 s long. WB_BOOKS=1 turns this on."""
    return _os.environ.get('WB_BOOKS', '0') == '1'


BOOK_TITLE = ('the bold claim itself, 3-9 words, starting with the author surname and a colon, ends with ONE emoji, '
              'e.g. Schopenhauer: Suffering Proves You Are Alive 🌫 or Sun Tzu: Know Your Enemy ⚔. TRUTH: the claim must be an idea that is really in THIS book and widely known to be from it; '
              'if you are not sure of an exact quote, state the idea in your own plain words, never invent a quote and never borrow a line from another author or book')
PLAIN_TITLE = 'starts with How or Why, 4-8 words, no question mark, ends with ONE emoji, e.g. How A Small Jar Saves Your Month 🫙'


def words(s): return re.findall(r"[A-Za-z0-9$%']+", s)


def short_label(s, n=14):
    """Round 11 (2026-12-14): cut a picture label at a word boundary ('Launching rocket' -> 'Launching', not 'Launching rock')."""
    s = str(s or '').strip()
    if len(s) <= n: return s
    cut = s[:n + 1].rsplit(' ', 1)[0].strip()
    return cut if cut and cut != s[:n + 1] else s[:n]


def _pictures_meaning():
    """True when the picture step is the meaning-first one (round 4): the workflow input WB_PICTURES, else rules.yml."""
    v = os.environ.get('WB_PICTURES')
    if not v:
        try:
            import sys
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'systems', 'shelfmade'))
            import rules as _r
            v = _r.load().get('pictures', 'meaning')
        except Exception:
            v = 'meaning'
    return str(v).lower() != 'words'


def clean_panel(p, max_items=5):
    """Return a safe panel or raise ValueError."""
    if not isinstance(p, dict) or not isinstance(p.get('sentences'), list) or not p['sentences']:
        raise ValueError('panel without sentences')
    out = {'title': str(p.get('title', '')).strip()[:28] or 'Next idea', 'tag': short_tag(p.get('tag')), 'sentences': []}
    n_items = 0
    for s in p['sentences']:
        say = str(s.get('say', '')).strip() if isinstance(s, dict) else ''
        say = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]', '', say).strip()   # no emoji in spoken text
        w = words(say)
        if not 5 <= len(w) <= 28:
            continue
        item = s.get('item') if isinstance(s.get('item'), dict) else None
        good = None
        if item and n_items < max_items:
            kind = item.get('kind')
            anchor = str(item.get('anchor', '')).strip().strip('.,!?"')
            if anchor.lower() not in [x.lower() for x in w]:
                anchor = next((x for x in w if len(x) > 3), w[0])
            if kind == 'emoji':
                ch = str(item.get('char', '')).strip()
                try:
                    import wb_emoji
                    ok = bool(ch) and len(ch) <= 8 and wb_emoji.available() and wb_emoji.icon(ch)
                except Exception:
                    ok = False
                if ok:
                    good = {'kind': 'icon', 'name': 'emoji:' + ch, 'label': short_label(item.get('label', '')), 'anchor': anchor}
            elif kind == 'icon':
                nm = str(item.get('name', '')).strip().lower()
                if nm in NAMES:
                    good = {'kind': 'icon', 'name': nm, 'label': short_label(item.get('label', '')), 'anchor': anchor}
            elif kind in ('text', 'number'):
                t = str(item.get('text', '')).strip()[:18]
                if t:
                    good = {'kind': kind, 'text': t, 'anchor': anchor, 'color': 'r' if item.get('color') == 'r' or kind == 'number' else 'k'}
            elif kind == 'cross' and n_items > 0:
                ref = item.get('ref')
                if isinstance(ref, int) and 0 <= ref < n_items:
                    good = {'kind': 'cross', 'target': ref, 'anchor': anchor}
            elif kind == 'arrow' and n_items > 1:
                a, b = item.get('frm'), item.get('to')
                if isinstance(a, int) and isinstance(b, int) and 0 <= a < n_items and 0 <= b <= n_items and a != b:
                    good = {'kind': 'arrow', 'frm': a, 'to': b, 'anchor': anchor}
        if not good and n_items < max_items:
            cand = [x for x in w if len(x) > 4 and not x.isdigit()] or w
            key = max(cand, key=len)
            good = {'kind': 'text', 'text': key[:18], 'anchor': key, 'color': 'k'}
        if good:
            n_items += 1
            if good['kind'] in ('arrow',) and good['to'] >= n_items:
                good = None; n_items -= 1
        out['sentences'].append({'say': say, 'item': good})
        if len(out['sentences']) >= max_items:
            break
    if len(out['sentences']) < 3:
        raise ValueError('panel too short after checks')
    return out


def check_book_title(topic, title, llm):
    """Second opinion on a book-mode title: is the claim really from that book and author? Returns a corrected title, or the original on any problem."""
    try:
        d = llm.json_call('You are a strict literature fact-checker. Return ONLY JSON.',
                          'Topic: %s\nTitle: %s\nIs the claim in this title an idea that is really in this book and widely known to be from this author? '
                          'If yes return {"ok":true}. If not, return {"ok":false,"title":"a corrected title in the same format (Surname: claim, 3-9 words, ONE emoji) stating an idea that truly is in this book"}.' % (topic, title),
                          temperature=0.1, max_tokens=300)
        if d.get('ok') is False and ':' in str(d.get('title', '')):
            print('book title corrected:', title, '->', d['title'], flush=True); return str(d['title'])[:90]
    except Exception as e:
        print('book title check skipped:', str(e)[:100], flush=True)
    return title


def fix_author_spelling(topic, title):
    """2026-12-20: gh695 went out for review as "Bennet: Habit Shapes Character" (the author is Arnold Bennett; gh575 had the
    same slip). The topic always carries the author's real name ('... by Arnold Bennett, and what ...'). If the surname at the
    head of the title is one letter away from the real surname, write the real one. No model involved."""
    import re
    try:
        m = re.search(r'"\s+by\s+([^,]+),', str(topic)); head, sep, rest = str(title).partition(':')
        if not m or not sep: return title
        real = m.group(1).strip().split()[-1]; got = head.strip().split()[-1] if head.strip() else ''
        if not got or got.lower() == real.lower(): return title
        a, b = got.lower(), real.lower()
        def near(a, b):   # one letter added, dropped or changed
            if abs(len(a) - len(b)) > 1: return False
            if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
            if len(a) > len(b): a, b = b, a
            return any(b[:i] + b[i + 1:] == a for i in range(len(b)))
        if near(a, b):
            fixed = head[:len(head) - len(head.lstrip())] + head.strip()[:len(head.strip()) - len(got)] + real + sep + rest
            print('author spelling corrected:', title, '->', fixed, flush=True); return fixed
    except Exception:
        pass
    return title


def outline(topic, minutes, llm):
    n = max(1, round(minutes * 60 / 80))
    p = (STYLE + 'Topic: %s\nPlan a %d-minute explainer in %d chapters (each about 90-100 seconds). '
         'Return {"title":"%s","symbol":"one recurring everyday symbol and what it stands for",'
         '"chapters":[{"title":"plain 2-4 word title","job":"what this chapter says, one sentence","analogy":"one real-life picture used to explain it"}]}. '
         'Chapter 1 opens with a short true story with numbers and ends by opening a question the viewer wants answered; the answer comes in the last chapters (curiosity loop). A chapter near the middle states the thesis in one line. Every chapter ends with a one-line teaser of the next. The last chapter gives one direct action the viewer does today.' % (topic, minutes, n, BOOK_TITLE if book_mode() else PLAIN_TITLE))
    d = llm.json_call(SYSTEM, p, temperature=0.7, max_tokens=2500)
    if book_mode() and d.get('title'):
        d['title'] = fix_author_spelling(topic, check_book_title(topic, d['title'], llm))
    ch = d.get('chapters')
    if not isinstance(ch, list) or len(ch) < 1:
        raise ValueError('outline too short')
    return d


def write_chapter(topic, out, i, llm, previous_say='', short=False):
    c = out['chapters'][i]
    last = i == len(out['chapters']) - 1
    if short:
        # vidIQ 2026-12-09: ShelfMade winners ran 19-26 s and kept 60-70% watched; 40-60 s Shorts kept about 40%. Now 2 panels x 3 sentences (about 60 words, 20-30 s).
        hook = ('The FIRST sentence (max 12 words) names the author and states the SAME claim as the video title "' + str(out.get('title', '')).replace('"', '') + '", e.g. "Schopenhauer said suffering is the only proof you are alive." '
                'Only ideas that are really in this book; never invent a quote. '
                'The next sentences say what it means for the viewer\'s life today, in plain words. ' if book_mode() else
                'The FIRST sentence (max 11 words) hooks in 2 seconds with ONE of: a contradiction ("Everything you know about X is backwards."), a pointed question to the viewer, a mid-action start, or a promise with a number ("Three seconds. That is all it takes."). ')
        _hk = os.environ.get('WB_HOOK_OPEN') == '1'   # 2026-12-14 hook-open test: 40-60 s, so 3 panels x 4 sentences (about 120 words)
        _cr = _hk and os.environ.get('WB_CREATIVE') == '1'   # 2026-12-14 creative test: faster pace, a new picture every 2-3 s
        shape = ((('with exactly 4 panels. Each panel has exactly 4 short punchy sentences of 6-9 words (about 30 words) and EVERY sentence has an item (never null); '
                  'items should be concrete objects that can move (a phone, a clock, a coin, a heart, a rocket), not words. NEVER repeat a picture: every item in the whole video uses a DIFFERENT emoji or icon, and every item has a short label. ' if _cr else
                  'with exactly 3 panels. Each panel has exactly 4 sentences of 9-12 words (about 42 words) and EVERY sentence has an item (never null). ') if _hk else
                  'with exactly 2 panels. Each panel has exactly 3 sentences of 8-12 words (about 30 words) and EVERY sentence has an item (never null). ') + hook +
                 'Never start with "Did you know". The last sentence closes the loop: it answers the hook and echoes its words, so the video replays smoothly.' + (' HOOK OPEN: the video starts on the FIRST item being drawn with no title card, so the first item must picture the everyday moment of the hook '
                 'concretely (a person, an object or a place from the hook, e.g. a baker, a phone, a clock), never an abstract symbol such as a brain, bulb, heart or check.' if os.environ.get('WB_HOOK_OPEN') == '1' else ''))
        if _pictures_meaning():
            # 2026-12-22 drawings round 4: the board draws only a thing a line NAMES (stations/script/see.py). Test build
            # 51059493500 short2 (Schopenhauer) had a whole room with no nameable thing (craving, hunger, boredom, desire):
            # four lines of words and no picture. So the lines themselves must carry the things.
            shape += (' NAMED THINGS: the drawing for a sentence shows exactly one ordinary physical object that the sentence NAMES with its own word '
                      '(a phone, a wheel, a coin, a ladder, a door, a candle), in its literal sense. So in EVERY panel at least 3 of the sentences must name such an object '
                      'that the idea is explained through (not "craving creates pain" but "craving is a cup with a hole in it"). Use a DIFFERENT object in each sentence. '
                      'Never use an object word only as a figure of speech for something else you cannot see.')
            # 2026-12-22 7:30 AM CT, test build 51065809519: the lines did name things (a heater, a dark room, a quiet song, reins,
            # a cliff) but 9 of 12 had no drawing in the set, so the board was mostly words. The writer now sees what CAN be drawn.
            try:
                import sys as _sy
                _sy.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'systems', 'shelfmade', 'stations', 'script'))
                import see as _see
                _menu = _see.menu(90, seed=str(topic) + '|' + str(i))
                if _menu:
                    shape += (' The artist can draw these objects, so choose the objects for your sentences from this list wherever one fits '
                              '(any other object may be shown as plain words only): ' + ', '.join(_menu) + '.')
            except Exception as _me:
                print('picture menu skipped:', str(_me)[:100], flush=True)
    else:
        shape = ('with 3 panels. Each panel has exactly 5 sentences (about 55-70 words) and EVERY sentence has an item (never null): '
                 'the pen draws what each sentence says, so there is never talking without drawing.')
    p = (STYLE + 'Topic: %s\nSymbol: %s\nWrite chapter %d of %d: "%s". Job: %s Analogy: %s.\n'
         'Return {"panels":[{"title":"2-4 words, named like a ROOM we walk into (e.g. The Kitchen, The Engine Room, The Vault)","tag":"optional year or number or null","sentences":[{"say":"one spoken sentence","item":{...}}]}]} %s '
         'An item is drawn on the whiteboard while that sentence is spoken, so each item shows what the sentence names. '
         'Item kinds: {"kind":"icon","name":ICON,"label":"<=14 chars or empty","anchor":"exact word from the sentence"}; {"kind":"text","text":"<=18 chars","color":"r or k","anchor":...}; '
         '{"kind":"number","text":"$10 or 30%%","anchor":...}; {"kind":"cross","ref":index of an earlier item in this panel,"anchor":...}; {"kind":"arrow","frm":earlier item index,"to":earlier item index,"anchor":...}. '
         'The video is a JOURNEY: each panel is a room, and the whole video goes deeper room by room (surface, how it works, the hidden cause, the secret). The LAST sentence of every panel is a short bridge that states ONE concrete fact from the book about what comes next, with a named thing in it (a person, an object, a place or a number), in your own fresh words; never the stock bridges "And that is where ... begins", "But the deeper truth ...", "The real power ..." (2026-12-21: the old examples here were copied into every Short); NEVER a door or room line ("Let\'s step inside", "Open the hidden door", "Now it gets weird") (owner rule 2026-12-20, refused by the quality check since 2026-12-21). The very last panel ends the video. '
         'Items are numbered 0,1,2... in the order they appear in the panel. ICON must be one of: %s. '
         'PREFER emoji items for every concrete thing named (fridge, bike pump, bread, rocket, brain, coin, tree...) and use the ICON list only for generic ideas (money, time, warning, check, idea). For emoji use {"kind":"emoji","char":"ONE emoji that shows it (any subject: animals, food, places, tools, science, sport, vehicles)","label":...,"anchor":...}. '
         '%s%s Previous chapter ended with: %s'
         % (topic, out.get('symbol', ''), i + 1, len(out['chapters']), c.get('title', ''), c.get('job', ''), c.get('analogy', ''), shape, ICON_LIST,
            'Open with a true story with real numbers, no greeting. ' if i == 0 and not short else '',
            'End with one direct action to do today.' if short and last else ('End with one direct action to do today, then one short sentence crediting where the idea comes from, then one line sending the viewer to the next video.' if last else ''), previous_say[:160] or 'nothing'))
    d = llm.json_call(SYSTEM, p, temperature=0.7, max_tokens=4500)
    panels = []
    for raw in d.get('panels', []):
        try:
            panels.append(clean_panel(raw))
        except ValueError:
            continue
    if len(panels) < 2:
        raise ValueError('chapter %d gave too few usable panels' % (i + 1))
    try:
        import wb_check; panels, _ok = wb_check.review(topic, panels, llm); print('chapter %d reviewed: %s' % (i + 1, 'fixed/confirmed' if _ok else 'kept as written'), flush=True)
    except Exception as _e:
        print('review error', str(_e)[:100], flush=True)
    return panels


def write(topic, minutes=8, llm=None, short=False, cache=None):
    """cache = JSON path: outline and finished chapters are saved so a retry after a free-AI quota hiccup resumes instead of starting over."""
    import time
    from pathlib import Path
    if llm is None:
        import llm as _l; llm = _l
    st = {}
    if cache and Path(cache).exists():
        try: st = json.loads(Path(cache).read_text())
        except Exception: st = {}
    def save():
        if cache: Path(cache).parent.mkdir(parents=True, exist_ok=True); Path(cache).write_text(json.dumps(st))
    out = st.get('outline')
    if not out:
        for _t in range(5):
            try: out = outline(topic, minutes, llm); break
            except Exception as e:
                print('outline retry %d: %s' % (_t + 1, str(e)[:100]), flush=True); time.sleep(20 * (_t + 1))
        if not out: raise RuntimeError('outline failed')
        if short: out['chapters'] = out['chapters'][:1]
        st['outline'] = out; st['done'] = []; save()
    panels, prev = [], ''
    for i in range(len(out['chapters'])):
        if i < len(st.get('done', [])):
            got = st['done'][i]
        else:
            got, err = None, None
            for _try in range(6):
                try:
                    got = write_chapter(topic, out, i, llm, prev, short); break
                except Exception as e:
                    err = e; print('chapter %d retry %d: %s' % (i + 1, _try + 1, str(e)[:120]), flush=True); time.sleep(15 * (_try + 1))
            if got is None: raise err
            st.setdefault('done', []).append(got); save()
        panels += got; prev = got[-1]['sentences'][-1]['say']
    return {'title': str(out.get('title', topic))[:90], 'topic': topic, 'panels': panels}


# TEST FIXTURE ONLY (original wording, not for publishing): lets the renderer/pipeline be tested without any AI call.
DEMO = {'title': 'Why A Small Buffer Saves A Small Bakery', 'topic': 'small cash buffer', 'panels': [
    {'title': 'The Bakery', 'tag': None, 'sentences': [
        {'say': 'A small bakery sells five hundred dollars of bread every single day.', 'item': {'kind': 'icon', 'name': 'house', 'label': 'bakery', 'anchor': 'bakery'}},
        {'say': 'After costs, it keeps about one hundred dollars of that.', 'item': {'kind': 'number', 'text': '$100', 'anchor': 'hundred'}},
        {'say': 'The owner spends every cent, because the shop feels safe.', 'item': {'kind': 'icon', 'name': 'wallet', 'label': 'spent', 'anchor': 'spends'}},
        {'say': 'Then one morning the oven breaks.', 'item': {'kind': 'icon', 'name': 'fire', 'label': 'oven', 'anchor': 'oven'}},
        {'say': 'The repair costs two thousand dollars, due this week.', 'item': {'kind': 'icon', 'name': 'warning', 'label': '$2,000', 'anchor': 'repair'}},
        {'say': 'With no buffer, the shop closes for twelve days.', 'item': {'kind': 'icon', 'name': 'calendar', 'label': '12 days', 'anchor': 'twelve'}}]},
    {'title': 'The Buffer', 'tag': None, 'sentences': [
        {'say': 'Now picture the same shop with one small jar.', 'item': {'kind': 'icon', 'name': 'jar', 'label': 'jar', 'anchor': 'jar'}},
        {'say': 'Each day the owner drops ten dollars into it.', 'item': {'kind': 'number', 'text': '$10', 'anchor': 'ten'}},
        {'say': 'It feels like nothing, and that is the point.', 'item': {'kind': 'icon', 'name': 'clock', 'label': 'daily', 'anchor': 'nothing'}},
        {'say': 'In seven months the jar holds two thousand dollars.', 'item': {'kind': 'icon', 'name': 'coins', 'label': '$2,000', 'anchor': 'jar'}},
        {'say': 'When the oven breaks, the owner pays the bill that day.', 'item': {'kind': 'icon', 'name': 'check', 'label': 'paid', 'anchor': 'pays'}},
        {'say': 'The shop never closes, and the bread keeps coming.', 'item': {'kind': 'icon', 'name': 'heart', 'label': 'open', 'anchor': 'closes'}}]},
    {'title': 'Your Jar', 'tag': None, 'sentences': [
        {'say': 'You can do the same thing this week.', 'item': {'kind': 'icon', 'name': 'person', 'label': 'you', 'anchor': 'you'}},
        {'say': 'Pick one small amount you will not miss.', 'item': {'kind': 'number', 'text': '$5', 'anchor': 'amount'}},
        {'say': 'Move it the moment your pay arrives.', 'item': {'kind': 'icon', 'name': 'phone', 'label': 'payday', 'anchor': 'pay'}},
        {'say': 'Do not wait for a better month.', 'item': {'kind': 'cross', 'ref': 2, 'anchor': 'wait'}},
        {'say': 'Start your jar today, and sleep better on the day something breaks.', 'item': {'kind': 'icon', 'name': 'bulb', 'label': 'start', 'anchor': 'today'}}]}]}
