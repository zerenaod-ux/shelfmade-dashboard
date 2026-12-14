"""How It Ticks 3D (owner 2026-12-14): narrate the seatbelt film with the channel voice (Kokoro af_heart, free, CPU)
and write timeline.json: when each beat starts and ends. The Blender film and the captions follow this timeline.
Usage: python tools/ht3d_voice.py OUTDIR [ASSET_DIR]"""
import json, sys, urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

BEATS = [  # the approved seatbelt script (content-engine data/scenes/authored-plans.json), lightly fitted to the 3D shots
    ("problem", "This seatbelt slides out easily. So how does it grab you in a crash?"),
    ("xray", "Let's look inside the door pillar! The belt is rolled up on a spool hiding right here."),
    ("spool", "Lean forward, and the spool turns to let more belt out, while a spring keeps pulling back."),
    ("secret", "Down here hides the secret: a tiny steel ball resting in a little cup, under a lever."),
    ("brake", "Now the car brakes hard! The ball keeps rolling forward and kicks the small lever up."),
    ("lock", "The lever hooks into the teeth on the spool, so the belt locks tight and holds you."),
    ("release", "When the car settles, the ball rolls back, the lever drops, and the spring winds the belt in."),
    ("drive", "Every time you drive, that tiny steel ball is ready to lock your belt in a blink."),
]
TITLE = "The secret ball inside your seatbelt"
VOICE, SPEED, LEAD, GAP, TAIL = "af_heart", 0.95, 0.35, 0.55, 0.8
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"


def main(out, assets=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    assets = Path(assets or out); assets.mkdir(parents=True, exist_ok=True)
    for name in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
        if not (assets / name).is_file():
            urllib.request.urlretrieve(BASE + name, assets / name)
    from kokoro_onnx import Kokoro
    k = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin"))
    t, beats, parts, sr = LEAD, [], [], 24000
    parts.append(np.zeros(int(LEAD * sr), np.float32))
    for i, (action, say) in enumerate(BEATS):
        audio, sr = k.create(say, voice=VOICE, speed=SPEED, lang="en-us")
        audio = np.asarray(audio, np.float32); dur = len(audio) / sr
        end = t + dur + (TAIL if i == len(BEATS) - 1 else GAP)
        beats.append({"action": action, "say": say, "start": round(t, 3), "voice_end": round(t + dur, 3), "end": round(end, 3)})
        parts += [audio, np.zeros(int((end - t - dur) * sr), np.float32)]
        t = end
    sf.write(out / "voice.wav", np.concatenate(parts), sr)
    (out / "timeline.json").write_text(json.dumps({"title": TITLE, "fps": 24, "seconds": round(t, 3), "beats": beats}, indent=1))
    print(f"VOICE {t:.1f} s, {sum(len(s.split()) for _, s in BEATS)} words")


if __name__ == "__main__":
    main(*sys.argv[1:])
