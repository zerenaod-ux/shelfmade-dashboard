"""YOUTUBE RULES PAGES WATCH (2026-12-21). Monthly: re-read every YouTube policy page that studio-private YOUTUBE-RULES.md
rests on, and compare a fingerprint of its visible text with the last one (data/rules/youtube-pages.json). A changed page
is NOT applied automatically: it is put on the owner's Needs you list (data/variety/owner-actions.json, key
'youtube-rules') so a person reads it and updates YOUTUBE-RULES.md and systems/shared/youtube_rules.py together."""
import datetime, hashlib, html, json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    'monetization (inauthentic + reused content)': 'https://support.google.com/youtube/answer/1311392',
    'altered or synthetic content disclosure': 'https://support.google.com/youtube/answer/14328491',
    'made for kids (COPPA)': 'https://support.google.com/youtube/answer/9528076',
    'kids and family quality principles': 'https://support.google.com/youtube/answer/10774223',
    'spam, deceptive practices and scams': 'https://support.google.com/youtube/answer/2801973',
    'medical misinformation': 'https://support.google.com/youtube/answer/13813322',
    'thumbnails': 'https://support.google.com/youtube/answer/9229980',
    'impersonation': 'https://support.google.com/youtube/answer/2801947',
    'fair use': 'https://support.google.com/youtube/answer/9783148',
    'Shorts monetization': 'https://support.google.com/youtube/answer/12504220',
}
STORE = ROOT / 'data/rules/youtube-pages.json'; OWNER = ROOT / 'data/variety/owner-actions.json'


def fingerprint(url):
    with urllib.request.urlopen(urllib.request.Request(url + '?hl=en', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r:
        t = r.read().decode('utf-8', 'replace')
    m = re.search(r'<article.*?</article>', t, re.S) or re.search(r'<body.*?</body>', t, re.S)
    text = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', m.group(0) if m else t, flags=re.S)))
    text = re.sub(r'\s+', ' ', text).strip()
    return hashlib.sha256(text.encode()).hexdigest()[:16], len(text)


def main():
    old = json.loads(STORE.read_text()) if STORE.exists() else {}
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'); changed = []
    for name, url in PAGES.items():
        try: fp, n = fingerprint(url)
        except Exception as e: print('could not read', name, str(e)[:80]); continue
        was = (old.get(url) or {}).get('fp')
        if was and was != fp: changed.append(name); print('CHANGED', name, url)
        else: print('same' if was else 'first read', name)
        old[url] = {'name': name, 'fp': fp, 'chars': n, 'read': now}
    STORE.parent.mkdir(parents=True, exist_ok=True); STORE.write_text(json.dumps(old, indent=1) + '\n')
    if changed:
        oa = json.loads(OWNER.read_text()) if OWNER.exists() else {}
        oa['youtube-rules'] = {'what': 'YouTube changed its policy pages: %s. Read them and update YOUTUBE-RULES.md and the rules check together (nothing was changed automatically)' % ', '.join(changed),
                               'since': now, 'source': 'tools/yt_rules_pages.py (monthly)'}
        OWNER.write_text(json.dumps(oa, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
