"""REPEAT_GUARD (2026-12-16, Doodles YouTube study): Doodles YouTube Shorts sit at 0 to 7 views while the same videos get 100+ on
Instagram. The channel kept re-posting the same jokes under new titles (friend blames drivers x2 on Dec 2, rate friend's cooking x3,
toaster x3, hoodie x2, Planning Fallacy and Rehearsal Trap posted twice). YouTube's Shorts feed tests each upload on a small audience
and repeats of a topic the channel already showed tend to get swiped, which shrinks the next test. This guard keeps a topic the channel
already posted on YouTube off YouTube (Instagram and TikTok still get it). Pure words, no AI, no network."""
import json, re
from pathlib import Path

STOP = set('how why the a an to of and in on for your you is it its at my our your with by from up out over into get gets got be are was '
           'were feel feels felt makes make made turn turns into leo mia ep episode part trap this that just every ever never one'.split())


def words(title):
    t = re.sub(r'\|.*$', '', str(title or ''))                    # drop " | Leo & Mia" and episode tags
    t = re.sub(r"[^A-Za-z' ]", ' ', t).lower().replace("'s", '')
    out = set()
    for w in t.split():
        w = w.strip("'")
        if len(w) < 3 or w in STOP: continue
        for suf in ('ing', 'ed', 'es', 's'):
            if w.endswith(suf) and len(w) - len(suf) >= 4: w = w[:-len(suf)]; break
        out.add(w)
    return out


def repeat_of(title, past_titles, need=0.6):
    """The past title this one repeats (most of its key words were already used), or None."""
    a = words(title)
    if len(a) < 2: return None
    best, score = None, 0.0
    for p in past_titles:
        b = words(p)
        if len(b) < 2: continue
        s = len(a & b) / min(len(a), len(b))
        if s > score: best, score = p, s
    return best if score >= need else None


def past_youtube_titles(root):
    try:
        return [v.get('title', '') for v in json.loads((Path(root) / 'data' / 'analytics' / 'doodles.json').read_text()).get('videos', [])]
    except (OSError, ValueError):
        return []
