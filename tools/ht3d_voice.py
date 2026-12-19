"""How It Ticks 3D (owner 2026-12-14): narrate a 3D film with the channel voice (Kokoro am_adam since 2026-12-19, was af_heart; free, CPU)
and write timeline.json: when each beat starts and ends. The Blender film and the captions follow this timeline.
Usage: python tools/ht3d_voice.py SCRIPT.json OUTDIR [ASSET_DIR]
SCRIPT.json (scripts/ht3d/<topic>.json): {"topic", "title", "beats": [{"action", "say"}, ...]}. Each topic's script
lives there, so any topic is one script file plus one scene module (motion_modal/scenes/<topic>.py)."""
import json, sys, urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

import os
# VOICE AND DELIVERY, owner 2026-12-19. He sent a reference Short (stapler, 137 s) plus its voice and asked for that way of
# talking, then picked voice 7 of 11 tests by ear: Kokoro am_adam.
# Measured that day, his recording against our click_pen voice.wav: speech fills 96% of the reference and 63% of ours;
# pauses of 0.25 s or more: 7 in 141 s against 23 in 47 s. Both run about 2.9 words a second overall, so ours spoke in fast
# bursts with long gaps. Cause: each sentence was voiced alone with Kokoro's own silence left on, plus 0.18 s between
# sentences and 0.55 s between beats. Now: silence trimmed off every sentence, pauses inside a sentence capped at
# 0.22 s, 0.10 s between sentences, 0.14 s between beats, and a slower speaking speed so the pace stays the same.
# PARKED, not deleted: the old voice. HT3D_VOICE=af_heart HT3D_SPEED=0.95 HT3D_GAP=0.55 HT3D_FLOW=0 brings it back.
VOICE = os.environ.get('HT3D_VOICE', 'am_adam')
SPEED = float(os.environ.get('HT3D_SPEED', '0.81'))   # measured on click_pen: 0.86 = 3.25 words a second, 0.78 = 2.74. Reference is 2.90, so 0.81 (between the two, not yet measured itself)
GAP = float(os.environ.get('HT3D_GAP', '0.14'))
FLOW = os.environ.get('HT3D_FLOW', '1') != '0'
SENT_GAP = 0.10 if FLOW else 0.18
LEAD, TAIL = (0.2 if FLOW else 0.35), 0.8


def flow(a, sr):
    """Trim the silence Kokoro leaves at both ends and cap any pause inside at 0.22 s."""
    a = np.asarray(a, np.float32)
    if not FLOW: return a
    nz = np.nonzero(np.abs(a) > 0.01)[0]
    if len(nz): a = a[max(0, nz[0] - int(.03 * sr)): nz[-1] + int(.04 * sr)]
    fr = int(.01 * sr); out, run = [], 0
    for j in range(0, len(a), fr):
        run = run + 1 if np.abs(a[j:j + fr]).max() < 0.01 else 0
        if run <= 22: out.append(a[j:j + fr])
    return np.concatenate(out) if out else a
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"


def main(script, out, assets=None):
    sc = json.loads(Path(script).read_text()); BEATS = [(b['action'], b['say']) for b in sc['beats']]; TITLE = sc.get('title', '')
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    assets = Path(assets or out); assets.mkdir(parents=True, exist_ok=True)
    for name in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
        if not (assets / name).is_file():
            urllib.request.urlretrieve(BASE + name, assets / name)
    from kokoro_onnx import Kokoro
    k = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    t, beats, parts, sr = LEAD, [], [], 24000
    parts.append(np.zeros(int(LEAD * sr), np.float32))
    build = sc.get('style') == 'build'   # 2026-12-15 build-from-zero style: each sentence voiced alone, so captions know its exact time
    for i, (action, say) in enumerate(BEATS):
        sents = []
        if build:
            import re
            chunks = [c for c in re.split(r'(?<=[.!?])\s+', say.strip()) if c]; pieces = []; tt = t
            for j, c in enumerate(chunks):
                a, sr = k.create(c, voice=VOICE, speed=SPEED, lang="en-us"); a = flow(a, sr)
                sents.append({"say": c, "start": round(tt, 3), "end": round(tt + len(a) / sr, 3)}); pieces.append(a); tt += len(a) / sr
                if j < len(chunks) - 1: pieces.append(np.zeros(int(SENT_GAP * sr), np.float32)); tt += SENT_GAP
            audio = np.concatenate(pieces)
        else:
            audio, sr = k.create(say, voice=VOICE, speed=SPEED, lang="en-us")
            audio = flow(audio, sr)
        audio = np.asarray(audio, np.float32); dur = len(audio) / sr
        end = t + dur + (TAIL if i == len(BEATS) - 1 else GAP)
        beats.append({"action": action, "say": say, "start": round(t, 3), "voice_end": round(t + dur, 3), "end": round(end, 3)})
        if sents: beats[-1]["sents"] = sents
        parts += [audio, np.zeros(int((end - t - dur) * sr), np.float32)]
        t = end
    sf.write(out / "voice.wav", np.concatenate(parts), sr)
    (out / "timeline.json").write_text(json.dumps({"topic": sc.get("topic"), "title": TITLE, "fps": 24, "seconds": round(t, 3), "beats": beats}, indent=1))
    print(f"VOICE {t:.1f} s, {sum(len(s.split()) for _, s in BEATS)} words")


if __name__ == "__main__":
    main(*sys.argv[1:])
