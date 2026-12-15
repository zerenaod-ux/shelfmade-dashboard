"""Tigrinya voice hunt (owner 2026-12-15: "hunt first" for an AI voice for Eritrean Doodles).
Makes the same 3 kids lines with (a) Meta MMS-TTS Tigrinya (free, CC-BY-NC: test only) and (b) Gemini TTS voices
(Tigrinya listed for the newest Gemini Flash TTS). Writes mp3s to data/eritrean-doodles/voice-tests/."""
import base64, json, os, subprocess, sys, urllib.request, wave
from pathlib import Path
OUT = Path('data/eritrean-doodles/voice-tests'); OUT.mkdir(parents=True, exist_ok=True)
LINES = ["ሰላም ቆልዑ! ኣነ ሊዮ እየ። ሎሚ ብሓንሳብ ክንጻወት ኢና!",
         "እታ ዓሻ ጤል ጫማኣ ኣብ ርእሳ ገይራ! ሃሃሃ!",
         "ንቑጸር! ሓደ፡ ክልተ፡ ሰለስተ፡ ኣርባዕተ፡ ሓሙሽተ!"]
TEXT = '  '.join(LINES)
log = []

def mp3(src, dst, af='loudnorm=I=-16:TP=-1.5'):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-af', af, '-ac', '2', '-ar', '44100', '-b:a', '160k', str(dst)], check=True)

def mms():
    import numpy as np, torch
    from transformers import VitsModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained('facebook/mms-tts-tir'); m = VitsModel.from_pretrained('facebook/mms-tts-tir')
    parts = []
    for i, t in enumerate(LINES):
        x = t
        if getattr(tok, 'is_uroman', False):
            import uroman as ur; x = ur.Uroman().romanize_string(t)
        torch.manual_seed(7 + i)
        with torch.no_grad(): w = m(**tok(x, return_tensors='pt'), ).waveform[0].numpy()
        parts += [w, np.zeros(int(.5 * m.config.sampling_rate), 'float32')]
    w = np.concatenate(parts); w = w / (abs(w).max() + 1e-9) * .9
    sr = m.config.sampling_rate
    with wave.open('/tmp/mms.wav', 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((w * 32767).astype('<i2').tobytes())
    mp3('/tmp/mms.wav', OUT / 'mms-plain.mp3')
    k = 1.15   # brighter, more cartoon-like
    mp3('/tmp/mms.wav', OUT / 'mms-kids.mp3', f'asetrate={int(sr*k)},aresample=44100,atempo={1/k*1.03:.4f},loudnorm=I=-16:TP=-1.5')
    log.append('mms ok')

def gemini_models():
    r = urllib.request.urlopen(urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=300',
                               headers={'x-goog-api-key': os.environ['GEMINI_API_KEY']}), timeout=60)
    return [m['name'].split('/')[-1] for m in json.load(r)['models'] if 'tts' in m['name']]

def gemini(model, voice):
    body = {'contents': [{'parts': [{'text': 'Read this Tigrinya text aloud in Tigrinya, warm, playful and clear, like a friendly narrator of a cartoon for little kids. Pause briefly between sentences:\n' + TEXT}]}],
            'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}}
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', json.dumps(body).encode(),
                                 {'x-goog-api-key': os.environ['GEMINI_API_KEY'], 'Content-Type': 'application/json'})
    try: d = json.load(urllib.request.urlopen(req, timeout=180))
    except urllib.error.HTTPError as e: log.append(f'{model} {voice} HTTP {e.code} {e.read()[:300]!r}'); return
    p = d['candidates'][0]['content']['parts'][0]['inlineData']
    raw = base64.b64decode(p['data']); rate = 24000
    if 'rate=' in p.get('mimeType', ''): rate = int(p['mimeType'].split('rate=')[1].split(';')[0])
    with wave.open('/tmp/g.wav', 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(raw)
    mp3('/tmp/g.wav', OUT / f'gemini-{model}-{voice}.mp3'); log.append(f'{model} {voice} ok {len(raw)/2/rate:.1f}s usage={d.get("usageMetadata")}')

try: mms()
except Exception as e: log.append('mms failed: ' + str(e)[:300])
try:
    ms = gemini_models(); log.append('gemini tts models: ' + ', '.join(ms))
    pick = [m for m in ms if '3.8' in m] or [m for m in ms if 'flash' in m] or ms
    for v in ('Puck', 'Leda', 'Kore'): gemini(pick[0], v)
except Exception as e: log.append('gemini failed: ' + str(e)[:300])
(OUT / 'log.txt').write_text('\n'.join(log) + '\n'); print('\n'.join(log))
