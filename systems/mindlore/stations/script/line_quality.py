"""LINE QUALITY (2026-12-20, MindLore writer): every sentence of the narration is checked for plain grammar slips and filler
before a story is accepted. Rule-based and free, so it never waits on an AI quota. A failure goes back to the writer as a
"fix this" note, like the other writer checks (story_short.py). Found the same day on ShelfMade: a slip like "every little
bad news" reached a test Short, and stock filler ("Wild, right?") was copied Short after Short.

Filler = a stock reaction line that adds no fact ("Wild, right?"). Short beat lines like "The result?" are the house style and
are NOT flagged: a first version that flagged every line of 3 words or less hit 140 of 150 past MindLore stories (checked 2026-12-20).

Checked against 223 past MindLore stories on 2026-12-20: 8 flagged, all real slips ("a endless", "a octopus",
"a involuntary", "a outcome", "Allison Allison"), plus one stock "Think about that." line.
"""
import re

FILLER = [r"\bwild,? right\b", r"\bcrazy,? right\b", r"\bpretty (wild|crazy|amazing)\b", r"\blet that sink in\b", r"\bthink about (it|that)\b\W*$",
          r"\bhere'?s the (thing|kicker|twist)\b", r"\bbelieve it or not\b", r"\byou won'?t believe\b", r"\bbut wait\b", r"\band that'?s not all\b",
          r"\bmind[- ]?blowing\b", r"\bisn'?t that (amazing|crazy|wild)\b", r"\bfun fact\b", r"\bguess what\b", r"\bstay with me\b"]
UNCOUNT = r"news|advice|information|furniture|evidence|research|knowledge|homework|luggage|equipment|feedback"
GRAMMAR = [
    (r"\b(?!had\b|that\b)(\w+) \1\b", 'a word is doubled: "{0}"'),
    (r"\ba (?=[aeiou]\w)(?!(?:uni|use|usu|uti|uto|ura|ure|one|once|eu|ur)\w*)", '"a" before a vowel sound: use "an"'),
    (r"\ban (?=[bcdfgjklmnpqrstvwxyz]\w)(?!(?:hour|honest|honou?r|heir)\w*)", '"an" before a consonant sound: use "a"'),
    (r"\b(?<!piece of )(?:a|an|every|each|many|several) (?:(?!of\b)\w+ ){0,2}(?:%s)\b(?=\s*(?:[.,;:!?]|$)|\s+(?:is|was|adds|makes|hurts|helps|comes|goes|has|feels|seems|gets|piles|counts)\b)" % UNCOUNT, '"{0}" uses a count word with a word that has no plural (news, advice, research...)'),
    (r"\b(?:%s)s\b" % UNCOUNT, '"{0}" has no plural form'),
    (r"\bmore (?:better|worse|easier|harder|faster|bigger|smaller|happier|sadder|stronger|weaker|older|younger)\b", 'double comparative: "{0}"'),
    (r"\bcould of|should of|would of\b", '"{0}" should be "could have / should have / would have"'),
    (r"\byour (?:welcome|right|wrong)\b", '"{0}" should use "you\'re"'),
    (r"\bits (?:a|the|not|been|going)\b", '"{0}" should use "it\'s"'),
]
# 2026-12-21 (series test 50775060660): the closing line "So next time you see a blank stare, remember that you think." stops
# mid-thought: it was cut short to pass the loop-echo check. A sentence that ENDS on a function word (the, that, to, of...),
# a linking verb (is, are...) or a verb that needs what follows (think, know, believe, remember, means...) is unfinished.
# Checked on 166 past MindLore stories (2026-12-21): 0 sentences end on one of these words, so this refuses nothing good.
UNFINISHED_END = set("""the a an to of and or but that which who whom whose because if than as with for from in on at by about into onto
is are was were be been being am think thinks thought know knows believe believes feel feels remember remembers realize realizes
mean means say says assume assumes your my their our his her its this these those very so not""".split())
FACT = re.compile(r"\d|percent|half|twice|third|quarter|study|studies|research|experiment|scientist|psycholog|university|found|showed|measured|[A-Z][a-z]+ (?:\d{4}|[A-Z])")


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', str(text or '').strip()) if s.strip()]


def problems(narration, hook=''):
    """List of 'fix this' notes for the writer; empty = every sentence passes."""
    out = []
    ss = sentences(narration)
    for i, s in enumerate(ss):
        low = s.lower()
        for rx, msg in GRAMMAR:
            m = re.search(rx, low)
            if m:
                out.append('grammar in sentence %d: %s' % (i + 1, msg.format(m.group(0).strip()))); break
        _w = re.findall(r"[a-z0-9']+", low)   # 2026-12-21 10:50 AM CT: digits count as words; "...at UVA in 2014." ends on 2014, not "in" (false refusals in run 50834495724)
        if _w and _w[-1] in UNFINISHED_END:
            out.append('sentence %d is unfinished: it stops on "%s" ("...%s"). Finish the thought: for a loop ending, repeat the opening claim in full' % (i + 1, _w[-1], s[-50:]))
        if any(re.search(rx, low) for rx in FILLER):
            out.append('sentence %d is filler ("%s"): replace it with a fact, a number or a step of the story' % (i + 1, s[:60]))
    # 2026-12-20 (series test mltest-creative-20261221-0112): sentence 2 said sentence 1 again ("triggers panic faster than
    # shouting" twice). Two NEIGHBOURING sentences sharing 5 words in a row say the same thing twice. Checked on 472 past
    # MindLore scripts (2026-12-20): any-pair with 4 words flagged 46 (10%), mostly stock phrases ("at the university of") and
    # the loop ending; neighbours with 5 words flag only real restatements.
    # 2026-12-20 (series test -0131): "The result? That's it." - two pivots in a row say nothing.
    if re.search(r"\bThe result\? That's it\.", narration): out.append('"The result? That\'s it." is two pivots with nothing between: use one, then the result itself')
    grams = []
    for s in ss:
        w = re.findall(r"[a-z']+", s.lower()); grams.append({tuple(w[k:k + 5]) for k in range(len(w) - 4)})
    for i in range(len(ss)):
        for j in range(i + 1, min(i + 2, len(ss))):
            if grams[i] & grams[j]:
                out.append('sentence %d repeats sentence %d ("%s"): say something new' % (j + 1, i + 1, ' '.join(sorted(grams[i] & grams[j])[0]))); break
    return out
