"""How It Ticks 3D (owner 2026-12-14): narrate a 3D film with the channel voice (Kokoro af_heart, free, CPU)
and write timeline.json: when each beat starts and ends. The Blender film and the captions follow this timeline.
Usage: python tools/ht3d_voice.py SCRIPT.json OUTDIR [ASSET_DIR]
SCRIPT.json (scripts/ht3d/<topic>.json): {"topic", "title", "beats": [{"action", "say"}, ...]}. Each topic's script
lives there, so any topic is one script file plus one scene module (motion_modal/scenes/<topic>.py)."""
import json, sys, urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

VOICE, SPEED, LEAD, GAP, TAIL = "af_heart", 0.95, 0.35, 0.55, 0.8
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
                a, sr = k.create(c, voice=VOICE, speed=SPEED, lang="en-us"); a = np.asarray(a, np.float32)
                sents.append({"say": c, "start": round(tt, 3), "end": round(tt + len(a) / sr, 3)}); pieces.append(a); tt += len(a) / sr
                if j < len(chunks) - 1: pieces.append(np.zeros(int(.18 * sr), np.float32)); tt += .18
            audio = np.concatenate(pieces)
        else:
            audio, sr = k.create(say, voice=VOICE, speed=SPEED, lang="en-us")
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
