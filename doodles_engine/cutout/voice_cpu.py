"""Doodles cut-out test (2026-12-14): Leo and Mia voices with the same free Qwen3-TTS model and speakers the
Doodles pipeline uses (Leo = Ryan, Mia = Vivian), on a plain CPU (GitHub runner). No GPU, no paid service.
stdin/argv: lines.json [{"who","text","instruct","wav"}]. Writes the wavs into the given folder."""
import json, sys, time
from pathlib import Path
import numpy as np, soundfile as sf, torch

jobs = json.load(open(sys.argv[1])); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
from qwen_tts import Qwen3TTSModel
t0 = time.time()
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice', device_map='cpu', dtype=torch.float32)
try: avail = [x.lower() for x in m.get_supported_speakers()]
except Exception: avail = []
def pick(pref):
    for p in pref:
        if not avail or p.lower() in avail: return p
    return pref[0]
SPK = {'leo': pick(['Ryan', 'Aiden', 'Eric', 'Dylan']), 'mia': pick(['Vivian', 'Serena', 'Ono_Anna'])}
print('voices', SPK, 'load', round(time.time() - t0), 's', flush=True)
for j in jobs:
    for attempt in range(3):
        try:
            wavs, sr = m.generate_custom_voice(text=j['text'], language='English', speaker=SPK[j['who']], instruct=j['instruct']); break
        except Exception as e:
            print('retry', attempt, str(e)[:120], flush=True)
    a = np.array(wavs[0], dtype='float32').reshape(-1)
    pk = float(np.max(np.abs(a))) or 1.0
    a = a * (0.95 / pk) if pk > 0.95 else a
    sf.write(out / j['wav'], a, int(sr), subtype='PCM_16'); print('voice', j['wav'], round(len(a) / sr, 2), 's', flush=True)
print('done', round(time.time() - t0), 's')
