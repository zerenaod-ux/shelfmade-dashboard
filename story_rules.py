"""STRICT STORYTELLING RULES (MindLore + ShelfMade). Every new script, full video or Short, must be told this way.
The model that writes the script gets RULES text in its prompt; check() then rejects any draft that breaks the rules and the writer retries with the exact complaints.
verify_claims() asks Wikipedia whether the researchers/groups the script names exist, so an invented study is caught before anything is built.
verify_claims(d, strict=True) (MindLore, 2026-12-20) goes further: every claim must match a REAL source (a paper in OpenAlex by that author, year +-1,
sharing the claim's topic words; or for a history fact a Wikipedia article naming the year, the who and the topic), and every number and year said in
the narration must belong to a matched claim. Reason: a test script said "70% of decisions favor the familiar, Greenwald 1998"; Greenwald is a real
psychologist, so the name-only check passed it, but no such finding exists.

Reference style (owner-approved):
  "You work 40 hours a week. Ancient humans worked way less than you think. In the 1960s, anthropologist Richard Lee studied the Kalahari !Kung people ... and tracked exactly how
   they spent their time. The result? Adults spent only about 15 to 20 hours a week finding food. That's it. ... So why do we assume ancient life was constant struggle? Because ...
   So next time you're exhausted after a 9-to-5, remember ... You work"      (the last words echo the opening, so it loops)
"""
import re, json, urllib.request, urllib.parse

CORE = (
    '\nSTORY STYLE (STRICT, no exceptions):\n'
    '1. OPENING: first a plain claim about the viewer\'s OWN life using "you" or "your" (for example "You work 40 hours a week."), then the surprise, from ONE of these angles (rotate, never the same angle twice in a row): (A) a real named study, (B) a history fact (a real event, invention or person, with a year), (C) an everyday habit explained by research. Never start with a greeting, the channel name or "In this video".\n'
    '2. SHORT SPOKEN SENTENCES: one idea each, 6-14 words on average. Plain words. Use the pivot lines "The result?" and "That\'s it." at least once.\n'
    '3. REAL EVIDENCE: name a researcher or institution, the place or group studied, a year or decade, and a number ("about 15 to 20 hours a week"). Say "about" for approximate figures. Use ONLY findings you are certain are real and well known. If you are not sure, leave it out. Never invent a study, a name, a quote or a number.\n'
    '4. WIDE VIEW: after the first study add that it was not one group (other studies or societies show the same), and give the name of the idea if it has one.\n'
    '5. THE VIEWER\'S DOUBT: ask the question the viewer is thinking ("So why do we assume ...?") and answer it with a fact, not an opinion.\n'
    '6. CLOSE: bring it back to the viewer\'s life today ("So next time you ..., remember ...") and make the LAST WORDS repeat the first words of the opening line, so the video loops.\n'
    '7. NEVER write: welcome, in this video, let\'s dive, delve, in conclusion, subscribe, thanks for watching, stay tuned, without further ado.\n'
    '9. EXPLICIT3 - the FIRST THREE SENTENCES must be shaped like this (copy the shape, not the words): sentence 1 = a plain claim about the viewer with you/your; sentence 2 = the surprise from your chosen angle (a study, a history fact or an everyday habit), using a word like actually, really, years ago, century, then, used to, history or research; sentence 3 = THE FINDING FIRST, then who found it. Lead with the number or the surprising fact and put the researcher and the year AFTER it ("Your focus lasts 8 seconds. Microsoft measured that in 2015." NOT "In 2015, Microsoft researchers measured about 8 seconds of focus."). RETENTION EVIDENCE 2026-12-16: on the most-watched MindLore Short, viewers hold 100 percent or more through the first 4.5 seconds, so the hook works, and then collapse from 55 percent to 23 percent between second 7 and second 12, exactly where the old "In <year>, <researcher>" opening of sentence 3 lands. The best-holding Short on the channel loses only 7 points across that same window. The attribution arriving before the payoff is what loses them, not the hook. Three examples of DIFFERENT angles (never copy their subjects): (A study) "You check your phone 90 times a day. Your attention is not what you think it is. In 2015, Microsoft researchers measured about 8 seconds of focus." (B history) "You drink coffee to wake up. Coffee was once banned in a city. In 1511, officials in Mecca closed the coffeehouses." (C habit) "You hum when you are nervous. That habit is actually calming your body. In 2018, researchers measured about 15 percent lower stress after humming." NEVER use the word "ancient" more than once in a script, and never as the opening angle two videos in a row.\n'
    '10. QUESTIONS - a full video needs at least 3 question sentences (for example "So why do we believe that?", "What did the researchers find?", "Does it still hold today?"), each answered with a fact right after it. A Short needs at least 1. Never use an underscore character anywhere.\n'
    '8. Return an extra JSON field "claims": [{"claim":"what the study found, in the words the paper itself uses","who":"researcher or group, e.g. Richard Lee","year":"1966 or 1960s","place":"where","paper":"the exact title of the published paper or book"}] with at least 2 real, checkable claims that you actually use in the narration. EVERY number and year you say in the narration must also appear in one of these claims, and each claim must be a real published finding by that researcher in that year: it is checked against a database of published papers.\n')
SHELF = ('\nSHELFMADE ANGLE: the video is "a book vs today". Open with a claim about the viewer\'s life, then show what the old book said about it and what later research found (named researcher, year, number). '
         'Be fair to the book: say what it got right and where research differs.\n')
MIND = ('\nMINDLORE ANGLE: a surprising truth about the viewer\'s own life, backed by a named real study, a real history fact (with a year) or an everyday habit explained by research. Pick the angle that fits the topic; the word "ancient" is allowed at most once and is not required.\n')
BANNED = re.compile(r"\b(welcome|in this video|let'?s dive|delve|in conclusion|subscribe|thanks? for watching|stay tuned|without further ado|today we(?: are|'re)? going to)\b", re.I)
CONTRAST = re.compile(r"\b(ancient|past|years? ago|centur(?:y|ies)|then|once|used to|history|historic\w*|today|now|modern|really|actually|wrong|myth|less|more than|fewer|decades?|old(?:er)?|before|warned|wrote|said|knew|believed|thought|claimed|argued|predicted|saw|researchers?|studies|study|scientists?|psycholog\w+|anthropolog\w+)\b", re.I)
YEAR = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])s?\b")
STOP = set('a an the and or but of to in on at for with from by is are was were be been it its this that these those you your we our they their he she his her i me my as if so than then there here do does did not no yes can could would should will just very really also about into over under up down out more most some any all each every one what why how who when'.split())

MICRO = ('\nMICRO SHORT (8-15 seconds, STRICT): ONE narration of 30-45 words, 3-5 short sentences. ONE bold, true, surprising claim about the viewer\'s mind, '
         'then who found it (a real named researcher or institution and a year, with a number), then one line that loops back to the first words. '
         'Use ONLY findings you are certain are real and well known, from a named researcher or research institution (never a journalist, magazine or blog). Never invent a study, a name or a number. Return the "claims" field with at least 2 real claims.\n')

# 2026-12-10 test: a micro Short cited a magazine piece by a journalist (Jonah Lehrer, The New Yorker) and said "1990s" while the claim said 2012.
WEAK_SOURCE = re.compile(r"\b(new yorker|magazine|newspaper|blog|forbes|huffington|buzzfeed|medium\.com|the (?:new york )?times|washington post|guardian|daily mail|article|podcast|ted talk|jonah lehrer|malcolm gladwell)\b", re.I)

def source_errors(d, narr):
    """Evidence must come from researchers or institutions, and the narration's year must match a claimed year."""
    bad = []; cl = [c for c in (d.get('claims') or []) if isinstance(c, dict)]
    if any(WEAK_SOURCE.search('%s %s' % (c.get('who', ''), c.get('place', ''))) for c in cl):
        bad.append('use a named researcher or research institution as the source, not a journalist, magazine, newspaper, blog or talk')
    said = set(m.group(1) for m in re.finditer(r"\b(1[0-9]{3}|20[0-2][0-9])s?\b", narr))
    claimed = set(m.group(1) for c in cl for m in re.finditer(r"\b(1[0-9]{3}|20[0-2][0-9])s?\b", str(c.get('year', ''))))
    if said and claimed and not (said & claimed) and not any(a[:3] == b[:3] for a in said for b in claimed):
        bad.append('the year said in the narration must match the year of a claim')
    return bad

def check_micro(d):
    """Lighter rules for the 8-15 s single-claim test (S12): you/your opening, a year, a number, a named source, no filler."""
    narr = str(d.get('narration', '')); sents = sentences(narr); bad = []
    if not 3 <= len(sents) <= 6: bad.append('use 3-5 short sentences')
    if not re.search(r"\b(you|your|you're)\b", sents[0] if sents else '', re.I): bad.append('the FIRST sentence must speak to the viewer with you/your')
    if not YEAR.search(narr): bad.append('name the year of the research')
    if not re.search(r"\d|percent|million|billion|hours|times", narr): bad.append('include at least one real number')
    if BANNED.search(narr): bad.append('remove filler: "%s"' % BANNED.search(narr).group(0))
    cl = [c for c in (d.get('claims') or []) if isinstance(c, dict) and c.get('who')]
    if len(cl) < 2: bad.append('add "claims": at least 2 real checkable claims with who/year/place')
    elif not any((re.findall(r"[A-Za-z!'-]+", str(c['who'])) or [''])[-1].lower() in narr.lower() for c in cl): bad.append('name the researcher or institution from "claims" in the narration')
    return bad + source_errors(d, narr)

def sentences(t): return [s.strip() for s in re.split(r'(?<=[.!?])\s+', re.sub(r'\s+', ' ', t).strip()) if s.strip()]
def toks(t): return [w for w in re.findall(r"[a-z']+", t.lower()) if w not in STOP and len(w) > 2]

def rules(brand, short=False):
    txt = CORE + (SHELF if brand == 'shelfmade' else MIND)
    if short: txt += 'SHORT FORMAT: ONE narration of 150-190 words (about 60-70 seconds), same style, same loop ending.\n'
    return txt

def check(d, brand='mindlore', short=False):
    """Returns a list of problems (empty = the draft follows the storytelling rules)."""
    bad = []
    secs = d.get('sections') or []
    narr = ' '.join(str(s.get('narration', '')) for s in secs) if secs else str(d.get('narration', ''))
    sents = sentences(narr)
    if len(sents) < 6: return ['too few sentences']
    avg = sum(len(s.split()) for s in sents) / len(sents)
    if avg > (15 if short else 17): bad.append('sentences are too long (average %.0f words); use short spoken sentences of 6-14 words' % avg)
    first = (secs[0].get('narration') if secs else narr) or ''
    fs = sentences(first)[:3]; head = ' '.join(fs)
    if not re.search(r"\b(you|your|you're)\b", fs[0] if fs else '', re.I) and not re.search(r'\d', fs[0] if fs else ''): bad.append('the FIRST sentence must be a claim about the viewer\'s own life using you/your')
    if not CONTRAST.search(head) and not YEAR.search(head): bad.append('within the first 3 sentences give the surprise (a real study, a history fact or an everyday habit explained by research)')
    if len(re.findall(r'\bancient\b', narr, re.I)) > 1: bad.append('the word "ancient" appears more than once; vary the wording (history fact, study, everyday habit)')
    if BANNED.search(narr): bad.append('remove filler openers/closers: "%s"' % BANNED.search(narr).group(0))
    years = set(m.group(0) for m in YEAR.finditer(narr))
    if len(years) < (1 if short else 2): bad.append('name at least %d real year(s) or decade(s) of the evidence' % (1 if short else 2))
    if not re.search(r"\d|percent|million|billion|hours|times as", narr): bad.append('include at least one real number')
    q = sum(1 for s in sents if s.endswith('?'))
    if q < (1 if short else 3): bad.append('ask the viewer\'s doubt as a question (at least %d question sentences) and answer it' % (1 if short else 3))
    if not re.search(r"\bThat's it\b|\bThat is it\b|\bThe result\b", narr): bad.append('use the pivot "The result?" or "That\'s it."')
    hook = d.get('hook') or (sents[0] if sents else '')
    last = ' '.join(sents[-2:]); ht = set(toks(hook)); lt = set(toks(last))
    if ht and len(ht & lt) < 1: bad.append('the last words must echo the opening line (reuse its key words) so the video loops')
    cl = d.get('claims')
    if not isinstance(cl, list) or len([c for c in cl if isinstance(c, dict)]) < 2: bad.append('add "claims": at least 2 real checkable claims with who/year/place')
    else:
        used = 0
        for c in cl:
            who = str(c.get('who', '')).strip(); yr = str(c.get('year', ''))
            if len(who) < 3 or not YEAR.search(yr): bad.append('each claim needs a real "who" and a year'); break
            last_w = re.findall(r"[A-Za-z!'À-ɏ-]+", who)[-1].lower() if re.findall(r"[A-Za-z!'À-ɏ-]+", who) else ''
            if last_w and last_w in narr.lower(): used += 1
        if used < 1 and not bad: bad.append('the researchers/groups in "claims" must be named in the narration')
    return bad + source_errors(d, narr)

def _wiki(query):
    url = 'https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch=' + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={'User-Agent': 'MindLoreFactCheck/1.0 (public educational channel)'})
    with urllib.request.urlopen(req, timeout=15) as r: return json.loads(r.read().decode('utf-8', 'ignore'))['query']['search']

def verify_claims(d, strict=False):
    """Soft fact check: every named researcher/group should turn up on Wikipedia. Returns (problems, report). Network trouble = no verdict (never blocks a build)."""
    if strict: return verify_strict(d)
    cl = [c for c in (d.get('claims') or []) if isinstance(c, dict)]
    report = []; missing = []; checked = 0
    for c in cl[:5]:
        who = str(c.get('who', '')).strip(); place = str(c.get('place', '')).strip(); parts = re.findall(r"[A-Za-z!'À-ɏ-]+", who)
        if not parts: continue
        sur = parts[-1].lower()
        try: res = _wiki(('%s %s' % (who, place)).strip())
        except Exception: return [], ['fact check skipped (Wikipedia not reachable)']
        checked += 1
        hit = any(sur in (r.get('title', '') + ' ' + re.sub('<[^>]+>', '', r.get('snippet', ''))).lower() for r in res)
        report.append('%s: %s' % (who, 'found on Wikipedia' if hit else 'NOT FOUND'))
        if not hit: missing.append(who)
    bad = []
    if checked and len(missing) * 2 > checked: bad.append('these named researchers/groups could not be verified, replace them with well-known real studies you are certain of: ' + ', '.join(missing))
    return bad, report

def evidence_lines(d):
    out = []
    for c in (d.get('claims') or []):
        if isinstance(c, dict) and c.get('who'): out.append('%s (%s%s): %s' % (c.get('who'), c.get('year', ''), ', ' + c['place'] if c.get('place') else '', str(c.get('claim', ''))[:160]))
    return out


# ---- STRICT SOURCE CHECK (MindLore, 2026-12-20) -------------------------------------------------------------------------
STOPW = set("""about after again also among and another any are around because been before being between both but by came can
could did does doing down during each even every from further had has have having her here him his how into its itself just
like made make many more most much must not now off once only other our out over own people participants subjects same she
should since some such than that the their them then there these they this those through too under until very was were what
when where which while who whom why will with would you your study studies researchers research found finding findings showed
show shows percent per cent group groups year years time times asked chose people's than""".split())
NUM = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)(?![\d.])')
# 2026-12-20 1:45 PM CT: a clock time ("3 a.m.") or an ordinal ("19th century") is not a statistic. The Dec 20 daily
# build refused a true Ekirch sleep script only because of "around 3 a.m." (run 50659625549).
NOT_STAT = re.compile(r"\b\d{1,2}(?::\d\d)?\s*(?:a\.?\s?m\b\.?|p\.?\s?m\b\.?|o'clock)|\b\d+(?:st|nd|rd|th)\b", re.I)

def _words(s):
    return {w[:5] for w in re.findall(r"[a-z]{4,}", str(s).lower()) if w not in STOPW}

def _qwords(s, n=3):
    """Full topic words for the search query, longest first (stems would not match anything in a search)."""
    ws = [w for w in dict.fromkeys(re.findall(r"[a-z]{5,}", str(s).lower())) if w not in STOPW]
    return sorted(ws, key=len, reverse=True)[:n]

def _years(y):
    y = str(y); m = re.search(r'(1[5-9]\d|20[0-2])(\d)(s?)', y)
    if not m: return None
    base = int(m.group(1) + m.group(2))
    return (base - 1, base + 10) if m.group(3) or re.search(r"\d0s", y) else (base - 1, base + 1)

def _get(url):
    import time
    last = None
    for wait in (0.3, 3, 8):   # paced, and a rate limit (HTTP 429) gets a longer wait instead of a false "unreachable"
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'MindLoreFactCheck/2.0 (public educational channel)'})
            with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode('utf-8', 'ignore'))
        except Exception as e: last = e
    raise last

def _abstract(inv):
    return ' '.join(inv.keys()) if isinstance(inv, dict) else ''

def _surnames(who):
    parts = [p for p in re.split(r"\band\b|,|&", str(who)) if p.strip()]
    out = []
    for p in parts:
        w = re.findall(r"[A-Za-z'À-ɏ-]{3,}", p)
        if w: out.append(w[-1].lower())
    return out

def match_claim(c, fetch=_get):
    """Returns (ok, why). A claim matches when a real source carries its who, its year and at least 2 of its topic words."""
    who = str(c.get('who', '')); yr = _years(c.get('year', '')); topic = _words(c.get('claim', ''))
    sur = _surnames(who)
    if not sur or not yr: return False, 'no who or no year'
    title = str(c.get('paper', '')).strip()
    if len(_words(title)) >= 2:   # the paper's own title: the strongest test (an invented finding has no real paper by that author)
        tw = _words(title)
        r = fetch('https://api.openalex.org/works?per-page=10&select=title,publication_year,authorships&filter=publication_year:%d-%d,title.search:%s'
                  % (yr[0] - 1, yr[1] + 1, urllib.parse.quote(' '.join(_qwords(title, 6)))))
        for w in (r.get('results') or []):
            names = ' '.join((a.get('author') or {}).get('display_name', '') for a in (w.get('authorships') or [])).lower()
            # 2026-12-20 9 PM CT: the title path matched a DIFFERENT Cartwright's 1991 paper ("Balance of care for the dying") for a
            # dream claim, because the writer's own title words were the only test. The matched paper must also share a word with the claim.
            if any(s in names for s in sur) and len(tw & _words(w.get('title') or '')) >= max(2, int(0.6 * len(tw))) and (not topic or topic & _words(w.get('title') or '')):
                return True, 'paper (title): %s (%s)' % ((w.get('title') or '')[:80], w.get('publication_year'))
    if len(topic) < 2: return False, 'claim text too thin to check'
    need = 3 if len(topic) >= 4 else 2   # a real source shares at least 3 of the claim's topic words
    base = 'https://api.openalex.org/works?per-page=50&select=title,publication_year,authorships,abstract_inverted_index&filter=publication_year:%d-%d,raw_author_name.search:%s' % (yr[0], yr[1], urllib.parse.quote(sur[0]))
    for extra in ['', ',title_and_abstract.search:' + urllib.parse.quote(' '.join(_qwords(c.get('claim', ''), 1)))]:
        for w in (fetch(base + extra).get('results') or []):
            names = ' '.join((a.get('author') or {}).get('display_name', '') + ' ' + ' '.join(i.get('display_name', '') for i in (a.get('institutions') or []))
                             for a in (w.get('authorships') or [])).lower()
            if not any(s in names for s in sur): continue
            shared = topic & _words((w.get('title') or '') + ' ' + _abstract(w.get('abstract_inverted_index')))
            if len(shared) >= need: return True, 'paper: %s (%s)' % ((w.get('title') or '')[:80], w.get('publication_year'))
    # second paper index (Semantic Scholar, free): same test, author + year + topic words in title or abstract
    try:
        s2 = fetch('https://api.semanticscholar.org/graph/v1/paper/search?limit=20&fields=title,abstract,authors,year&year=%d-%d&query=%s'
                   % (yr[0], yr[1], urllib.parse.quote(sur[0] + ' ' + ' '.join(_qwords(c.get('claim', ''), 3)))))
        for w in (s2.get('data') or []):
            names = ' '.join(a.get('name', '') for a in (w.get('authors') or [])).lower()
            if any(s in names for s in sur) and len(topic & _words('%s %s' % (w.get('title') or '', w.get('abstract') or ''))) >= need:
                return True, 'paper: %s (%s)' % ((w.get('title') or '')[:80], w.get('year'))
    except Exception: pass   # a busy second index is not a verdict; OpenAlex and Wikipedia still decide
    # history facts and institutions: a Wikipedia article must carry the year, the who and 2 topic words in its snippet or title
    y0 = str(c.get('year', ''))[:4]
    wurl = 'https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch=' + urllib.parse.quote('%s %s %s' % (who, y0, ' '.join(sorted(topic)[:4])))
    for r in ((fetch(wurl).get('query') or {}).get('search') or []):
        txt = (r.get('title', '') + ' ' + re.sub('<[^>]+>', '', r.get('snippet', ''))).lower()
        if y0 in txt and any(s in txt for s in sur) and len(topic & _words(txt)) >= need:
            return True, 'wikipedia: ' + r.get('title', '')
    return False, 'no real source carries this who, year and finding'

LAST_OK = []   # (claim, matched source) of the last verify_strict call, for the verified study bank

def verify_strict(d, fetch=_get):
    del LAST_OK[:]
    cl = [c for c in (d.get('claims') or []) if isinstance(c, dict)]
    narr = ' '.join(s.get('narration', '') for s in (d.get('sections') or [])) or str(d.get('narration', ''))
    bad, report, ok_claims = [], [], []
    if not cl: return ['give the "claims" field with the real source of every finding'], ['no claims']
    for c in cl[:6]:
        try: ok, why = match_claim(c, fetch)
        except Exception as e:
            return ['the source search could not be reached; no script passes without its sources checked'], ['source search unreachable: %s' % str(e)[:80]]
        report.append('%s %s: %s' % (c.get('who', ''), c.get('year', ''), ('OK ' if ok else 'NOT MATCHED ') + why))
        if ok: ok_claims.append(c); LAST_OK.append((c, why))
        else: bad.append('no real source found for "%s" (%s %s); use only findings you are certain of, with the real author and year' % (str(c.get('claim', ''))[:70], c.get('who', ''), c.get('year', '')))
    good_txt = ' '.join('%s %s' % (c.get('claim', ''), c.get('year', '')) for c in ok_claims)
    good_nums = set(NUM.findall(good_txt))
    for n in NUM.findall(NOT_STAT.sub(' ', narr)):
        if n not in good_nums:
            bad.append('the number %s in the narration is not in any checked claim; put it in a claim with its real source or remove it' % n); report.append('number %s: no checked source' % n)
    return bad, report


# 2026-12-20 1:45 PM CT: VERIFIED STUDY BANK. Every claim the strict check matched to a real paper is kept, with the
# matched paper. The writer is shown these on its later tries, so a refused draft can be rewritten around a study that is
# known to be real instead of being held for the owner. Measured before: Dec 20 daily build 0 of 2 verified (both held).
BANK = 'data/mindlore/verified-claims.json'

def bank_load(root='.'):
    import os
    try: return json.load(open(os.path.join(root, BANK)))
    except Exception: return []

def bank_add(claims_ok, root='.', why=None):
    import os
    b = bank_load(root); seen = {(x.get('who', '').lower(), str(x.get('year'))) for x in b}
    for c in claims_ok:
        k = (str(c.get('who', '')).lower(), str(c.get('year')))
        if k in seen: continue
        b.append({k2: c.get(k2) for k2 in ('claim', 'who', 'year', 'place', 'paper')} | {'matched': (why or {}).get(k, '')}); seen.add(k)
    os.makedirs(os.path.dirname(os.path.join(root, BANK)), exist_ok=True)
    json.dump(b, open(os.path.join(root, BANK), 'w'), indent=1, ensure_ascii=False)
    return b

def bank_prompt(root='.', used=(), n=12):
    b = [x for x in bank_load(root) if str(x.get('who', '')).lower() not in {u.lower() for u in used}]
    if not b: return ''
    return ('\nVERIFIED STUDIES (our source check matched each to its real paper). If a claim of yours was refused, build the Short '
            'around ONE of these instead, with this exact who, year and paper title, and only numbers stated here: ' +
            ' | '.join('%s %s, "%s": %s' % (x['who'], x['year'], x.get('paper') or '', x['claim']) for x in b[:n]) + '\n')
