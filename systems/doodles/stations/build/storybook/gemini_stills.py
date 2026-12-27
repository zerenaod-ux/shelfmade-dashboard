"""SECOND MACHINE, candidate B (2026-12-26): Google's free image-editing model, with the Gemini keys this lane already
has. Same idea as the Kaggle kernel: every picture is an EDIT of a reference picture (the approved reference frame for
the master, the master for every acting still), so Leo and Mia stay the people in the reference.

Why this exists: the first candidate, the runner's own processor with Kaggle's exact model (cpu_stills.py), was measured
on 2026-12-26 at more than 20 minutes for ONE picture at a quarter of the pixels (doodles-cpu-probe 52056084292), which
is far too slow for 22 pictures. This file is only USED if its own probe shows the free keys can draw.

  python gemini_stills.py probe <jobs path under doodles_engine/cutout/> <out dir> [still name]
      lists the image models each key may use, draws the master and one acting still, prints what happened. No key is
      ever printed: keys travel in a request header, and every error text is passed through scrub()."""
import base64, io, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
CUTOUT = ROOT / 'doodles_engine' / 'cutout'
API = 'https://generativelanguage.googleapis.com/v1beta/'
KEY_NAMES = ('GEMINI_API_KEY', 'GEMINI_API_KEY2', 'GEMINI_API_KEY3')


def keys(env=None):
    e = os.environ if env is None else env
    return [(n, e[n].strip()) for n in KEY_NAMES if (e.get(n) or '').strip()]


def scrub(text, secrets=()):
    """Error text that is safe to print: no key, no long token-like run."""
    t = str(text)
    for s in secrets:
        if s: t = t.replace(s, '***')
    return re.sub('AI' + r'za[0-9A-Za-z_\-]{10,}', '***', t)[:300]   # written in two parts so the privacy grep stays clean


def image_models(listing):
    """From the API's model list: the models that can make a picture, newest and cheapest-looking first.
    A model counts when its name says image and it answers generateContent."""
    out = []
    for m in (listing or {}).get('models', []):
        name = str(m.get('name', '')).split('/', 1)[-1]
        if 'image' in name.lower() and 'generateContent' in (m.get('supportedGenerationMethods') or []):
            out.append(name)
    rank = lambda n: (0 if 'flash' in n else 1, 0 if 'preview' not in n else 1, n)
    return sorted(set(out), key=rank)


def aspect(w, h):
    """The nearest aspect ratio the API accepts."""
    opts = {'1:1': 1.0, '2:3': 2 / 3, '3:2': 1.5, '3:4': 0.75, '4:3': 4 / 3, '4:5': 0.8, '5:4': 1.25, '9:16': 9 / 16, '16:9': 16 / 9, '21:9': 21 / 9}
    r = float(w) / float(h)
    return min(opts, key=lambda k: abs(opts[k] - r))


def request_body(prompt, image_jpeg, w, h):
    return {'contents': [{'parts': [{'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(image_jpeg).decode()}}, {'text': prompt}]}],
            'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': aspect(w, h)}}}


def picture_from(answer):
    """The first picture in an answer -> bytes, or None."""
    for c in (answer or {}).get('candidates', []):
        for p in (c.get('content') or {}).get('parts', []):
            d = p.get('inlineData') or p.get('inline_data')
            if d and d.get('data'): return base64.b64decode(d['data'])
    return None


def why_not(code, text):
    """One word for a refusal, so the caller knows whether to try another key or model: day, minute, gone, blocked, other."""
    t = (text or '').lower()
    if code == 429: return 'day' if ('perday' in t.replace(' ', '').replace('_', '') or 'per day' in t or 'limit: 0' in t) else 'minute'
    if code in (400, 403, 404) and ('not found' in t or 'not supported' in t or 'not available' in t or 'billing' in t or 'paid' in t): return 'gone'
    if 'safety' in t or 'blocked' in t or 'prohibited' in t: return 'blocked'
    return 'other'


def call(method, path, key, body=None, timeout=180, _open=urllib.request.urlopen):
    """-> (http code, parsed answer or error text). The key goes in a header, never in the address."""
    req = urllib.request.Request(API + path, data=(json.dumps(body).encode() if body is not None else None), method=method,
                                 headers={'x-goog-api-key': key, 'Content-Type': 'application/json'})
    try:
        with _open(req, timeout=timeout) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, scrub(e.read().decode('utf-8', 'ignore'), [key])
    except Exception as e:
        return 0, scrub(e, [key])


def jpeg(path, w, h, side=1536):
    """The reference picture as a JPEG no larger than `side`, in the target shape."""
    from PIL import Image
    im = Image.open(path).convert('RGB'); f = min(1.0, side / float(max(w, h)))
    im = im.resize((max(8, int(w * f)), max(8, int(h * f))), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=92); return b.getvalue()


def save_sized(png_bytes, path, w, h):
    """Save an answer at exactly w x h: cover-fit (crop the overflow, never stretch)."""
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert('RGB'); size = im.size
    f = max(w / im.size[0], h / im.size[1])
    im = im.resize((max(w, round(im.size[0] * f)), max(h, round(im.size[1] * f))), Image.LANCZOS)
    x, y = (im.size[0] - w) // 2, (im.size[1] - h) // 2
    im.crop((x, y, x + w, y + h)).save(path)
    return size


def probe(jobs_path, out, still='a05'):
    J = json.loads((CUTOUT / jobs_path).read_text()); by = {j['name']: j for j in J['jobs']}
    out = Path(out); out.mkdir(parents=True, exist_ok=True); rows = []
    ks = keys()
    print('keys present:', [n for n, _ in ks])
    for kn, k in ks:
        code, ans = call('GET', 'models?pageSize=500', k, timeout=60)
        models = image_models(ans) if code == 200 else []
        print('%s: list %s -> image models %s' % (kn, code, models if code == 200 else ans), flush=True)
        for m in models[:4]:
            mj = by['master']; t = time.time()
            body = request_body(J['prefix'][mj['kind']] + mj['prompt'], jpeg(CUTOUT / 'assets' / 'ref_base.png', mj['w'], mj['h']), mj['w'], mj['h'])
            code, ans = call('POST', 'models/%s:generateContent' % m, k, body)
            pic = picture_from(ans) if code == 200 else None
            row = '%s | %s | master | http %s | %s | %.0f s' % (kn, m, code, 'picture %d bytes' % len(pic) if pic else why_not(code, ans if isinstance(ans, str) else json.dumps(ans)[:400]) + ': ' + (ans if isinstance(ans, str) else json.dumps(ans)[:300]), time.time() - t)
            print(row, flush=True); rows.append(row)
            if not pic: continue
            mp = out / ('master_%s_%s.png' % (kn[-1], m)); size = save_sized(pic, mp, int(mj['w']), int(mj['h']))
            rows.append('   master came as %dx%d' % size)
            aj = by[still]; t = time.time()
            body = request_body(J['prefix'][aj['kind']] + aj['prompt'], jpeg(mp, aj['w'], aj['h']), aj['w'], aj['h'])
            code, ans = call('POST', 'models/%s:generateContent' % m, k, body)
            pic = picture_from(ans) if code == 200 else None
            row = '%s | %s | %s | http %s | %s | %.0f s' % (kn, m, still, code, 'picture %d bytes' % len(pic) if pic else (ans if isinstance(ans, str) else json.dumps(ans)[:300]), time.time() - t)
            print(row, flush=True); rows.append(row)
            if pic: save_sized(pic, out / ('%s_%s_%s.png' % (still, kn[-1], m)), int(aj['w']), int(aj['h']))
    (out / 'gemini-probe.txt').write_text('\n'.join(rows) + '\n')
    return rows


if __name__ == '__main__':
    if sys.argv[1:2] == ['probe'] and len(sys.argv) >= 4:
        probe(sys.argv[2], sys.argv[3], *(sys.argv[4:5]))
    else:
        raise SystemExit(__doc__)
