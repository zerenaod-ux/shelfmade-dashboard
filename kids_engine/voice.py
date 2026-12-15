"""Geary Town voices (2026-12-15): each character speaks with its own free Kokoro voice (kids_engine/bible.json "voices"),
slower than How It Ticks. Writes voice.wav (24 kHz), voice_<speaker>.wav stems are not needed: the timeline carries a
mouth curve per beat (loudness at 24 fps, 0..1) so the 3D mouths open wide on loud words and close between words.

Timing per beat: start -> voice_end (speech) -> +0.6 s gap -> +hold (action time from the script) -> +2.0 s if it is a
question to the viewer (kids get time to answer). Usage: python -m kids_engine.voice EPISODE.json OUTDIR [ASSETS]"""
import json, sys, urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BIBLE = json.loads((HERE / 'bible.json').read_text())
BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/'
LEAD, GAP, TAIL, FPS = 0.6, 0.6, 1.2, 24


def mouth_curve(audio, sr, fps=FPS):
    """Loudness per video frame, 0..1, with fast open and slower close, so lips move like speech."""
    hop = int(sr / fps); n = max(1, int(np.ceil(len(audio) / hop)))
    pad = np.zeros(n * hop, np.float32); pad[:len(audio)] = audio
    rms = np.sqrt((pad.reshape(n, hop) ** 2).mean(1) + 1e-12)
    ref = np.percentile(rms, 95) if rms.max() > 0 else 1.
    v = np.clip(rms / max(ref, 1e-6), 0, 1.2) / 1.2
    v[v < .08] = 0
    out = np.zeros_like(v); cur = 0.
    for i, x in enumerate(v):
        cur = x if x > cur else cur * .55 + x * .45   # opens at once, closes over ~2 frames
        out[i] = cur
    return [round(float(x), 3) for x in out]


def plan_times(durations, beats):
    """durations: speech seconds per beat. Returns (beat timing dicts, total seconds). Pure, testable without Kokoro."""
    t, out = LEAD, []
    for i, (d, b) in enumerate(zip(durations, beats)):
        end = t + d + GAP + float(b.get('hold', 0)) + (BIBLE['rules']['ask_pause_s'] if b.get('ask') else 0)
        if i == len(beats) - 1: end += TAIL
        out.append({'start': round(t, 3), 'voice_end': round(t + d, 3), 'end': round(end, 3)})
        t = end
    return out, round(t, 3)


def main(episode, out, assets=None):
    import soundfile as sf
    ep = json.loads(Path(episode).read_text()); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    assets = Path(assets or out); assets.mkdir(parents=True, exist_ok=True)
    for name in ('kokoro-v1.0.int8.onnx', 'voices-v1.0.bin'):
        if not (assets / name).is_file(): urllib.request.urlretrieve(BASE + name, assets / name)
    from kokoro_onnx import Kokoro
    k = Kokoro(str(assets / 'kokoro-v1.0.int8.onnx'), str(assets / 'voices-v1.0.bin'))
    clips, sr = [], 24000
    for b in ep['beats']:
        v = BIBLE['voices'][b['speaker']]
        a, sr = k.create(b['say'], voice=v['kokoro'], speed=v['speed'], lang='en-us')
        a = np.asarray(a, np.float32); peak = np.abs(a).max() or 1.; clips.append(a / peak * .8)
    times, total = plan_times([len(c) / sr for c in clips], ep['beats'])
    track = np.zeros(int(total * sr) + sr, np.float32); beats = []
    for b, c, tm in zip(ep['beats'], clips, times):
        i = int(tm['start'] * sr); track[i:i + len(c)] += c
        beats.append({'action': b['action'], 'speaker': b['speaker'], 'say': b['say'], **tm, 'mouth': mouth_curve(c, sr),
                      **({'ask': True} if b.get('ask') else {}), **({'music': b['music']} if b.get('music') else {}),
                      'sfx': b.get('sfx', [])})
    sf.write(out / 'voice.wav', track[:int(total * sr)], sr)
    tl = {'id': ep['id'], 'title': ep['title'], 'badge': ep.get('badge', ''), 'lesson': ep.get('lesson'), 'fps': FPS,
          'seconds': total, 'beats': beats, 'shorts': ep.get('shorts', [])}
    (out / 'timeline.json').write_text(json.dumps(tl))
    print(f"VOICE {total:.1f} s, {len(beats)} beats")


if __name__ == '__main__':
    main(*sys.argv[1:])
