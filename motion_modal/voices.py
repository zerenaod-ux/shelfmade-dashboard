"""Makes the two voice tracks for the InfiniteTalk test (CPU, same Qwen3-TTS voices as the channel). Each track has the other one's turn as silence."""
import sys, numpy as np, soundfile as sf, torch
sys.path.insert(0, 'doodles_engine'); import voices as V
from qwen_tts import Qwen3TTSModel
LINES = [('leo', 'excited', "Day one of no phone. I'm a new man."), ('mia', 'deadpan', 'You started six minutes ago.'),
         ('leo', 'confident', 'Six strong minutes, Mia. Six.')]
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice', device_map='cpu', dtype=torch.float32)
SR = 16000; gap = np.zeros(int(.25 * SR), 'float32'); tr = {'leo': [], 'mia': []}
for who, feel, text in LINES:
    w, sr = m.generate_custom_voice(text=text, language='English', speaker={'leo': 'Ryan', 'mia': 'Vivian'}[who], instruct=V.BASE[who] + V.FEEL[feel])
    a = np.array(w[0], 'float32').reshape(-1); a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype('float32')
    a *= .9 / max(1e-3, float(np.abs(a).max()))
    for k in tr: tr[k] += [a if k == who else np.zeros_like(a), gap]
for k in tr: sf.write(f'motion_modal/{k}.wav', np.concatenate(tr[k]), SR); print(k, round(sum(len(x) for x in tr[k]) / SR, 2), 's')
