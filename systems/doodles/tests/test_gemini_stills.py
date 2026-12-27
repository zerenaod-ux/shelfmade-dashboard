"""2026-12-26: offline tests for gemini_stills.py (second machine, candidate B: a free image-editing model).
No network, no key: the API is a fake, and the key in these tests is a made-up word."""
import base64, io, json, sys, urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import gemini_stills as G

FAKE = 'A' + 'Iza' + 'x' * 30     # shaped like a key, not a key


def test_keys_only_the_ones_that_are_set():
    assert G.keys({'GEMINI_API_KEY': ' k1 ', 'GEMINI_API_KEY2': '', 'OTHER': 'x'}) == [('GEMINI_API_KEY', 'k1')]
    assert G.keys({}) == []


def test_scrub_never_lets_a_key_through():
    t = G.scrub('bad request for key=%s and again %s' % (FAKE, 'secret-word'), ['secret-word'])
    assert FAKE not in t and 'secret-word' not in t and '***' in t
    assert len(G.scrub('x' * 1000)) == 300


def test_image_models_only_picture_makers_flash_first():
    listing = {'models': [
        {'name': 'models/gemini-2.5-pro', 'supportedGenerationMethods': ['generateContent']},
        {'name': 'models/gemini-3-pro-image-preview', 'supportedGenerationMethods': ['generateContent']},
        {'name': 'models/gemini-2.5-flash-image', 'supportedGenerationMethods': ['generateContent']},
        {'name': 'models/imagen-image-x', 'supportedGenerationMethods': ['predict']}]}
    assert G.image_models(listing) == ['gemini-2.5-flash-image', 'gemini-3-pro-image-preview']
    assert G.image_models(None) == [] and G.image_models({}) == []


def test_aspect_is_the_nearest_allowed_shape():
    assert G.aspect(1088, 1920) == '9:16'
    assert G.aspect(1920, 1080) == '16:9'
    assert G.aspect(1000, 1000) == '1:1'


def test_request_body_carries_the_reference_picture_then_the_prompt():
    b = G.request_body('draw it', b'JPEGBYTES', 1088, 1920)
    parts = b['contents'][0]['parts']
    assert base64.b64decode(parts[0]['inline_data']['data']) == b'JPEGBYTES' and parts[1] == {'text': 'draw it'}
    assert b['generationConfig']['imageConfig']['aspectRatio'] == '9:16'


def test_picture_from_reads_either_spelling_and_none_when_absent():
    d = base64.b64encode(b'PNG').decode()
    assert G.picture_from({'candidates': [{'content': {'parts': [{'text': 'hi'}, {'inlineData': {'data': d}}]}}]}) == b'PNG'
    assert G.picture_from({'candidates': [{'content': {'parts': [{'inline_data': {'data': d}}]}}]}) == b'PNG'
    assert G.picture_from({'candidates': [{'content': {'parts': [{'text': 'no picture'}]}}]}) is None
    assert G.picture_from(None) is None and G.picture_from({'candidates': [{}]}) is None


def test_why_not_tells_day_limit_from_minute_limit_and_gone():
    assert G.why_not(429, 'Quota exceeded for metric generate_content_free_tier_requests, limit: 0') == 'day'
    assert G.why_not(429, 'GenerateRequestsPerDayPerProjectPerModel-FreeTier') == 'day'
    assert G.why_not(429, 'GenerateRequestsPerMinutePerProjectPerModel') == 'minute'
    assert G.why_not(404, 'models/x is not found') == 'gone'
    assert G.why_not(400, 'blocked by safety') == 'blocked'
    assert G.why_not(500, 'boom') == 'other'


class _Resp:
    status = 200
    def __init__(self, body): self._b = body
    def read(self): return self._b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_call_puts_the_key_in_a_header_never_in_the_address():
    seen = {}
    def fake_open(req, timeout=0):
        seen['url'] = req.full_url; seen['key'] = req.get_header('X-goog-api-key'); return _Resp(b'{"ok": 1}')
    assert G.call('GET', 'models', FAKE, _open=fake_open) == (200, {'ok': 1})
    assert FAKE not in seen['url'] and seen['key'] == FAKE


def test_call_returns_a_scrubbed_error_and_never_raises():
    def http_error(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 429, 'Too Many', {}, io.BytesIO(('quota for %s' % FAKE).encode()))
    code, text = G.call('POST', 'models/m:generateContent', FAKE, {'a': 1}, _open=http_error)
    assert code == 429 and FAKE not in text
    def broken(req, timeout=0): raise OSError('no route %s' % FAKE)
    code, text = G.call('GET', 'models', FAKE, _open=broken)
    assert code == 0 and FAKE not in text


def test_jpeg_and_save_sized_keep_the_shape(tmp_path):
    from PIL import Image
    src = tmp_path / 'ref.png'; Image.new('RGB', (400, 300), (10, 200, 30)).save(src)
    j = G.jpeg(src, 1088, 1920, side=512)
    assert Image.open(io.BytesIO(j)).size == (290, 512)          # the target shape, no side over 512
    b = io.BytesIO(); Image.new('RGB', (1024, 1024), (1, 2, 3)).save(b, 'PNG')
    out = tmp_path / 'o.png'
    assert G.save_sized(b.getvalue(), out, 1088, 1920) == (1024, 1024)
    assert Image.open(out).size == (1088, 1920)                  # cover-fit: cropped, never stretched
