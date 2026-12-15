"""Eritrean Doodles test (2026-12-15): ask Gemini to watch the clip and list who speaks when (man / boy), with
Tigrinya text, English meaning, tone and what each person does. Also lists the Gemini image models. Writes
data/eritrean-doodles/tests/yonas1-beats.json and models.txt."""
import base64, json, os, urllib.request, urllib.error
K = os.environ['GEMINI_API_KEY']; OUT = 'data/eritrean-doodles/tests'; os.makedirs(OUT, exist_ok=True)
def call(model, body):
    r = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={K}',
                               json.dumps(body).encode(), {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r, timeout=600))
ms = json.load(urllib.request.urlopen(f'https://generativelanguage.googleapis.com/v1beta/models?pageSize=300&key={K}'))['models']
names = [m['name'].split('/')[-1] for m in ms]
open(f'{OUT}/models.txt', 'w').write('\n'.join(names))
print('image models:', [n for n in names if 'image' in n or 'imagen' in n])
flash = [n for n in names if 'flash' in n and 'image' not in n and 'tts' not in n and 'live' not in n and 'audio' not in n]
pro = [n for n in names if 'pro' in n and 'image' not in n and 'tts' not in n]
model = os.environ.get('MODEL') or (sorted(pro)[-1] if pro else sorted(flash)[-1])
print('using', model)
vid = base64.b64encode(open('data/eritrean-doodles/clips/yonas-maynas-1.mp4', 'rb').read()).decode()
prompt = """Watch this 73-second Eritrean comedy sketch (Tigrinya). Two people: MAN (adult, orange polo, beanie, apron) and BOY (child, grey jacket).
Return ONLY JSON: {"summary": "...plain English summary of the story and the joke...",
"setting": "...the place...",
"beats": [{"start": seconds, "end": seconds, "speaker": "man"|"boy"|"none", "tigrinya": "...", "english": "...",
"tone": "...", "man_action": "...what the man is doing/feeling, pose", "boy_action": "...", "both_on_screen": true|false}]}
Split at every change of speaker and every big reaction (laugh, shock, slap, bending, pointing). Times must be accurate to 0.2 s,
cover 0 to the end with no gaps, and match the audio exactly. Non-speech parts (pauses, sounds) get speaker "none"."""
body = {'contents': [{'parts': [{'inline_data': {'mime_type': 'video/mp4', 'data': vid}}, {'text': prompt}]}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.2}}
try: d = call(model, body)
except urllib.error.HTTPError as e: print('HTTP', e.code, e.read()[:500]); raise
t = d['candidates'][0]['content']['parts'][0]['text']
j = json.loads(t); j['model'] = model; j['usage'] = d.get('usageMetadata')
json.dump(j, open(f'{OUT}/yonas1-beats.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(j, ensure_ascii=False)[:3000])
