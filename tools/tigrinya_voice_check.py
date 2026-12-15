"""Ask a Gemini model to transcribe each Tigrinya sample back into Ge'ez script (a rough check that the words are
right; the owner's ear is the real judge)."""
import base64, json, os, urllib.request
from pathlib import Path
D = Path('data/eritrean-doodles/voice-tests'); out = []
for f in sorted(D.glob('*.mp3')):
    body = {'contents': [{'parts': [{'inlineData': {'mimeType': 'audio/mp3', 'data': base64.b64encode(f.read_bytes()).decode()}},
            {'text': 'Transcribe this Tigrinya speech exactly in Ge\'ez script. Then on a new line rate 1-10 how clear and natural the Tigrinya pronunciation is, and say if it sounds like a native speaker. Short answer.'}]}]}
    req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent', json.dumps(body).encode(),
                                 {'x-goog-api-key': os.environ['GEMINI_API_KEY'], 'Content-Type': 'application/json'})
    try: t = json.load(urllib.request.urlopen(req, timeout=120))['candidates'][0]['content']['parts'][0]['text']
    except Exception as e: t = 'error ' + str(e)[:200]
    out.append(f'== {f.name}\n{t.strip()}\n')
(D / 'check.txt').write_text('\n'.join(out)); print('\n'.join(out))
