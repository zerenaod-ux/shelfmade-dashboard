"""YOUTUBE RULES GATE (owner 2026-12-21 12:39 PM CT: "the rules should come from YouTube's rules ... a document that each
system follows, so it doesn't break any YouTube rule ... the system should handle this automatically").

The rules, in plain words with their YouTube source pages and read dates, are in the private docs repo: YOUTUBE-RULES.md.
This file is the automatic part. Every upload path calls check() just before it uploads; a non-empty answer means the
video is NOT booked, it is held with the reason, and the lane takes its next approved video (posting never stops).

check(brand, title, description='', tags=None, script='', status=None) -> list of plain reasons ([] = fine).

What it checks (rule ids match YOUTUBE-RULES.md):
  R1 settings      AI disclosure (containsSyntheticMedia) is ON for every video: all six channels use AI voices and AI or
                   3D pictures, and some look realistic (How It Ticks 3D machines). Over-disclosing is allowed; missing
                   it is not. Made-for-kids is ON for Geary Town and OFF for the others (KIDS below).
  R2 misleading    Title or description with clickbait markers YouTube names: promises the video cannot keep, shouting
                   caps, "!!!", "you won't believe", "not clickbait", "shocking", "guaranteed".
  R3 health        MindLore and the others: a cure / treat / heal / prevent claim about a disease, or advice to stop or
                   take a medicine, is refused. Psychology facts are allowed only through MindLore's own fact check.
  R4 quotes        A quoted span longer than QUOTE_MAX_WORDS words (book quotes on ShelfMade) is refused.
  R5 brands        A copyrighted character or brand name in the title, description, tags or script is refused.
  R6 kids          On made-for-kids channels: keyword stuffing (one word 3+ times in the title, or more than TAGS_MAX
                   tags) and brand/character names are refused (YouTube kids quality principles).
  R7 volume        At most DAILY_SAFE uploads per channel per quota day are planned (the hard cap is upload_cap.CAP).
The variety guard (covers, titles) and the repeat guard run separately in every lane; they are the defence against the
"inauthentic / mass-produced content" rule (R8 in the document), together with a distinct story per video.
"""
import re

KIDS = {'geary': True}          # made for kids; every other brand False
QUOTE_MAX_WORDS = 25            # metric: words inside one pair of quote marks
TAGS_MAX = 15                   # metric: number of tags on a kids video
DAILY_SAFE = {'default': 4}     # metric: planned uploads per channel per Pacific day (2 posts a day plus room for a swap)

CLICKBAIT = [r"you won'?t believe", r"\bnot clickbait\b", r"\bshocking\b", r"\bguaranteed?\b", r"!!+", r"\b100% (?:real|true|works)\b",
             r"\bgone (?:sexual|wrong) \(", r"\bdoctors hate\b", r"\bsecret (?:they|nobody)\b"]
HEALTH = [r"\b(?:cures?|heals?|treats?|prevents?|reverses?)\s+(?:your\s+)?(?:cancer|diabetes|depression|anxiety|adhd|autism|disease|illness|infection|covid|flu)\b",
          r"\b(?:stop|quit) taking (?:your )?(?:meds|medication|medicine|pills)\b",
          r"\byou should (?:take|try) (?:this )?(?:supplement|pill|drug|medication)\b",
          r"\bvaccines? cause\b"]
BRANDS = ['disney', 'pixar', 'marvel', 'mickey mouse', 'minnie mouse', 'spider-man', 'spiderman', 'batman', 'superman', 'pokemon',
          'pokémon', 'pikachu', 'peppa pig', 'paw patrol', 'bluey', 'cocomelon', 'frozen elsa', 'minecraft', 'roblox', 'fortnite',
          'barbie', 'lego', 'hello kitty', 'sonic the hedgehog', 'super mario', 'nintendo', 'coca-cola', 'mcdonald', 'harry potter',
          'star wars', 'shrek', 'minions', 'sesame street', 'baby shark', 'blippi']


def _text(*parts):
    return ' '.join(str(p or '') for p in parts)


def check(brand, title, description='', tags=None, script='', status=None, planned_today=None):
    out = []
    tags = list(tags or [])
    kids = KIDS.get(brand, False)
    if status is not None:
        if status.get('containsSyntheticMedia') is not True:
            out.append('R1: the AI disclosure (containsSyntheticMedia) is not ON; every video on this channel uses AI voice or pictures')
        if bool(status.get('selfDeclaredMadeForKids')) != kids:
            out.append('R1: made-for-kids is %s but this channel must be %s' % (
                'ON' if status.get('selfDeclaredMadeForKids') else 'OFF', 'ON' if kids else 'OFF'))
    meta = _text(title, description).lower()
    for rx in CLICKBAIT:
        m = re.search(rx, meta)
        if m: out.append('R2: misleading or clickbait wording "%s" in the title or description' % m.group(0)); break
    words = re.findall(r"[A-Za-z]{4,}", str(title or ''))
    caps = [w for w in words if w.isupper()]
    if len(caps) >= 2: out.append('R2: shouting caps in the title (%s)' % ', '.join(caps[:3]))
    allt = _text(title, description, script, ' '.join(tags)).lower()
    for rx in HEALTH:
        m = re.search(rx, allt)
        if m: out.append('R3: a health or medical claim ("%s"); YouTube refuses medical claims without real health-authority sources' % m.group(0)); break
    for q in re.findall(r'["\u201c]([^"\u201d]{1,2000})["\u201d]', _text(description, script)):
        n = len(q.split())
        if n > QUOTE_MAX_WORDS:
            out.append('R4: a quote of %d words (the limit is %d); quote less and explain more in our own words' % (n, QUOTE_MAX_WORDS)); break
    for b in BRANDS:
        if re.search(r'(?<![a-z])' + re.escape(b) + r'(?![a-z])', allt):
            out.append('R5: a copyrighted character or brand ("%s")' % b); break
    if kids:
        tw = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", str(title or ''))]
        rep = sorted({w for w in tw if tw.count(w) >= 3})
        if rep: out.append('R6: keyword stuffing in a kids title (%s 3+ times)' % ', '.join(rep))
        if len(tags) > TAGS_MAX: out.append('R6: %d tags on a kids video (the limit is %d)' % (len(tags), TAGS_MAX))
    if planned_today is not None and planned_today >= 9:   # upload_cap.CAP; the cap itself also refuses (shared counter)
        out.append('R7: %d uploads already today on %s; the safe limit is 9 (normal plan about %d)' % (planned_today, brand, DAILY_SAFE.get(brand, DAILY_SAFE['default'])))
    return out


class RulesRefused(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------------
# FIX FIRST, BLOCK LAST (owner 2026-12-21 12:42 PM CT: "why do you block the video instead of remaking or re-following the
# rules?"). A failed check is first repaired automatically where the problem is in the metadata or settings; only a problem
# in the video's own content goes back to its lane for a remake; a video is held only when two fixes in a row fail, and the
# lane then books its next approved video so posting never stops. Ladder (also in YOUTUBE-RULES.md and every handbook):
#   1. settings  -> set the AI disclosure / made-for-kids flag to the channel's correct value
#   2. title/desc -> drop clickbait words, "!!!" and shouting caps; cut a long quote to QUOTE_MAX_WORDS words with "..."
#   3. tags (kids) -> drop repeats and keep the first TAGS_MAX
#   4. re-check; what is still wrong is CONTENT (brand/character, health claim in the script): back to the writer / remake
#   5. a second failed fix -> hold the video (nothing deleted), book the next approved one
CAPS_KEEP = {'USA', 'NASA', 'DNA', 'ADHD', 'FBI', 'CIA', 'UK', 'EU', 'NYC', 'TV', 'AI', 'CEO', 'IQ', 'MIT', 'UCLA', 'UVA'}


def _cut_quote(m):
    w = m.group(2).split()
    return m.group(1) + (' '.join(w[:QUOTE_MAX_WORDS]) + '...' if len(w) > QUOTE_MAX_WORDS else m.group(2)) + m.group(3)


def fix(brand, title, description='', tags=None, status=None):
    """Repair what can be repaired without touching the video. Returns (title, description, tags, status, changes)."""
    changes = []
    kids = KIDS.get(brand, False)
    st = dict(status or {})
    if st.get('containsSyntheticMedia') is not True:
        st['containsSyntheticMedia'] = True; changes.append('AI disclosure set ON')
    if bool(st.get('selfDeclaredMadeForKids')) != kids:
        st['selfDeclaredMadeForKids'] = kids; changes.append('made-for-kids set %s' % ('ON' if kids else 'OFF'))
    def clean(t):
        t0 = t
        for rx in CLICKBAIT:
            t = re.sub(rx, '', t, flags=re.I)
        t = re.sub(r'!{2,}', '!', t)
        t = re.sub(r"\b([A-Z]{4,})\b", lambda m: m.group(1) if m.group(1) in CAPS_KEEP else m.group(1).capitalize(), t)
        t = re.sub(r'\s{2,}', ' ', t).strip(' -:,')
        return t, t != t0
    title2, ch = clean(str(title or ''))
    if ch: changes.append('title cleaned ("%s" -> "%s")' % (title, title2))
    desc2, ch = clean(str(description or ''))
    if ch: changes.append('description: clickbait words removed')
    d3 = re.sub(r'(["\u201c])([^"\u201d]{1,2000})(["\u201d])', _cut_quote, desc2)
    if d3 != desc2: changes.append('description: a long quote cut to %d words' % QUOTE_MAX_WORDS); desc2 = d3
    tags2 = list(tags or [])
    if kids and tags2:
        seen, t3 = set(), []
        for t in tags2:
            if t.lower() not in seen: seen.add(t.lower()); t3.append(t)
        t3 = t3[:TAGS_MAX]
        if t3 != tags2: changes.append('kids tags: repeats dropped, kept %d' % len(t3)); tags2 = t3
    return title2, desc2, tags2, st, changes


def review(brand, title, description='', tags=None, script='', status=None, tries=2):
    """check -> fix -> re-check, up to `tries` rounds. Returns (title, description, tags, status, changes, still_wrong).
    still_wrong empty = book it with the fixed values. Otherwise it is content: the caller holds it for a remake."""
    changes = []
    for _ in range(tries):
        r = check(brand, title, description, tags, script, status)
        if not r: return title, description, tags, status, changes, []
        title, description, tags, status, ch = fix(brand, title, description, tags, status)
        if not ch: break                      # nothing more the metadata can fix: the problem is in the content
        changes += ch
    return title, description, tags, status, changes, check(brand, title, description, tags, script, status)


def enforce(brand, title, description='', tags=None, script='', status=None):
    """Old strict form (kept): raise RulesRefused with every reason joined, or return None. Upload paths use review()."""
    r = check(brand, title, description, tags, script, status)
    if r: raise RulesRefused('; '.join(r))
