"""C1 QUESTIONS BECOME VIDEOS (How It Ticks, 2026-12-20). Reads every comment on the channel's videos, keeps the real
questions (a question mark, or starting with how/why/what/does/can/is/do), groups them by the machine they ask about, and
writes the groups, most asked first. Report only: a script made from it is reviewed like any other before it is queued.
Privacy: no commenter names are stored, only the comment text (already public on YouTube) and the video id.
Run in a workflow with the How It Ticks key:  python systems/howitticks/stations/ideas/questions.py out.json"""
import json, re, sys, urllib.parse
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools'))

Q = re.compile(r"\?|^(how|why|what|does|do|can|is|are|where|when|which)\b", re.I)
STOP = set('the a an and or of to in on is it this that what how why does do can you your i my me be are was with for from '
           'at by so if not no just like video really thing things they them its it\'s there their he she we our would could'
           ' should one more about get got make makes made work works working'.split())


def is_question(text):
    t = text.strip()
    return bool(Q.search(t)) and len(t.split()) >= 3


def key_words(text):
    return [w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2]


def group(questions):
    """Group by the most frequent content word each question shares with others (simple, explainable)."""
    freq = defaultdict(int)
    for q in questions:
        for w in set(key_words(q['text'])): freq[w] += 1
    groups = defaultdict(list)
    for q in questions:
        ws = sorted(set(key_words(q['text'])), key=lambda w: (-freq[w], w))
        groups[ws[0] if ws else 'other'].append(q)
    return sorted(({'topic_word': k, 'count': len(v), 'questions': v} for k, v in groups.items()), key=lambda g: -g['count'])


def fetch(access, channel):
    import yt_ht
    out, page = [], ''
    while True:
        u = ('https://www.googleapis.com/youtube/v3/commentThreads?part=snippet,replies&maxResults=100&textFormat=plainText'
             '&allThreadsRelatedToChannelId=' + channel + ('&pageToken=' + page if page else ''))
        with yt_ht.http(u, headers={'Authorization': 'Bearer ' + access}) as r: d = json.load(r)
        for it in d.get('items', []):
            s = it['snippet']['topLevelComment']['snippet']
            if s.get('authorChannelId', {}).get('value') == channel: continue   # skip the channel's own comments
            out.append({'video': it['snippet'].get('videoId'), 'text': s.get('textDisplay', '')[:400], 'likes': s.get('likeCount', 0),
                        'at': s.get('publishedAt', '')[:10]})
        page = d.get('nextPageToken')
        if not page or len(out) > 2000: return out


def main(out):
    import yt_ht
    a = yt_ht.token(); comments = fetch(a, yt_ht.CHANNEL)
    qs = [c for c in comments if is_question(c['text'])]
    res = {'read_at': __import__('datetime').datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'comments': len(comments),
           'questions': len(qs), 'groups': group(qs)}
    Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print('QUESTIONS', json.dumps({k: res[k] for k in ('read_at', 'comments', 'questions')}),
          [(g['topic_word'], g['count']) for g in res['groups'][:8]])


if __name__ == '__main__':
    main(sys.argv[1])
