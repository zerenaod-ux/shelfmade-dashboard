"""Pack a whiteboard build for the ShelfMade review/publish flow: python wb_pack.py OUTDIR short|long NAME -> out/sm-wb-NAME.zip
short: final.mp4 + POST_THIS.txt   long: NAME_LONGFORM.mp4 + POST_THIS.txt (same shapes review_publish.py already reads)."""
import sys, zipfile
from pathlib import Path

d, kind, name = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
out = Path('out'); out.mkdir(exist_ok=True)
z = out / ('sm-wb-%s.zip' % name)
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(d / 'WHITEBOARD.mp4', 'final.mp4' if kind == 'short' else '%s_LONGFORM.mp4' % name)
    f.write(d / 'POST_THIS.txt', 'POST_THIS.txt')
    if (d / 'cover.jpg').exists(): f.write(d / 'cover.jpg', 'cover.jpg')
    try:   # 2026-12-20 Opening Lab record (which first sentences were tried, their scores, which one is spoken); the review job ignores it
        import json as _j
        _ol = _j.loads((d / 'script.json').read_text()).get('opening_lab')
        if _ol: f.writestr('OPENING_LAB.json', _j.dumps(_ol, indent=1, ensure_ascii=False))
    except Exception: pass
    if (d / 'STYLE.txt').exists(): f.write(d / 'STYLE.txt', 'STYLE.txt')
    if (d / 'VOICE_FALLBACK.txt').exists(): f.write(d / 'VOICE_FALLBACK.txt', 'VOICE_FALLBACK.txt')   # 2026-12-20: Bella fallback build, never auto-approved
    if (d / 'script.json').exists(): f.write(d / 'script.json', 'script.json')   # 2026-12-20: kept so a booked Short can be re-voiced later from its own script (the Andrew return found none saved)   # creative style marker (2026-12-14): posts first
print(z, z.stat().st_size // 1024, 'KB')
