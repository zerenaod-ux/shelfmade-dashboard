"""How It Ticks 3D (owner 2026-12-14): narrate a 3D film with the channel voice (since 2026-12-19: Kokoro af_bella, faster and brightened; was af_heart; free, CPU)
and write timeline.json: when each beat starts and ends. The Blender film and the captions follow this timeline.
Usage: python tools/ht3d_voice.py SCRIPT.json OUTDIR [ASSET_DIR]
SCRIPT.json (scripts/ht3d/<topic>.json): {"topic", "title", "beats": [{"action", "say"}, ...]}. Each topic's script
lives there, so any topic is one script file plus one scene module (motion_modal/scenes/<topic>.py)."""
import json, sys, urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

import os, time
# VOICE AND DELIVERY, owner 2026-12-19. He sent a reference Short (stapler, 137 s) plus its voice and asked for that way of
# talking, then picked voice 7 of 11 tests by ear: Kokoro am_adam.
# Measured that day, his recording against our click_pen voice.wav: speech fills 96% of the reference and 63% of ours;
# pauses of 0.25 s or more: 7 in 141 s against 23 in 47 s. Both run about 2.9 words a second overall, so ours spoke in fast
# bursts with long gaps. Cause: each sentence was voiced alone with Kokoro's own silence left on, plus 0.18 s between
# sentences and 0.55 s between beats. Now: silence trimmed off every sentence, pauses inside a sentence capped at
# 0.22 s, 0.10 s between sentences, 0.14 s between beats, and a slower speaking speed so the pace stays the same.
# PARKED, not deleted: the old voice. HT3D_VOICE=af_heart HT3D_SPEED=0.95 HT3D_GAP=0.55 HT3D_FLOW=0 brings it back.
# 2026-12-19 11:18 AM CT, owner after hearing Adam alone ("a little slow and not energetic") and four more tests:
# "option 4 ... make this permanent in how it ticks system". Option 4 = Adam mixed with a stronger voice
# (65% am_adam + 35% am_fenrir), speed 0.90, then pitch up 3%, a presence lift at 3.2 kHz and light compression.
# Adam alone at 0.81 is parked: HT3D_VOICE=am_adam HT3D_SPEED=0.81 HT3D_FX=0.
# 2026-12-19 11:28 AM CT, ten minutes later, owner changed the pick: "Bella ... the same stronger voice, faster and
# brighter. make this permanent ... since all the videos in how it ticks started with her just we need to fix the speed
# energy". So: a woman's voice again (the channel's films so far use af_heart, also a woman), Kokoro af_bella, with
# the same treatment: speed 0.90, pitch up 3%, presence lift, light compression, steady flow.
# Parked: the Adam + Fenrir mix (HT3D_VOICE='am_adam:0.65+am_fenrir:0.35'), Adam alone, and af_heart.
VOICE = os.environ.get('HT3D_VOICE', 'af_bella')
# 2026-12-20 1:52 PM CT owner REVERSED Bella: ShelfMade back to the Microsoft Andrew voice ("Bella is very not interesting,
# Andrew is more interesting"), then "Yeah, even in How It Ticks". So the default engine is edge-tts Andrew with Bella's
# treatment (faster rate, the same brightness chain below, steady flow; the film is raised to -14 LUFS by ht3d_mux).
# Bella is PARKED, not deleted: HT3D_ENGINE=kokoro brings her back, and she is the automatic fallback when the
# Microsoft service fails, so a render is never lost to a voice problem.
ENGINE = os.environ.get('HT3D_ENGINE', 'edge')
EDGE_VOICES = ('en-US-AndrewMultilingualNeural', 'en-US-AndrewNeural')
EDGE_RATE = int(os.environ.get('HT3D_EDGE_RATE', '0'))   # MEASURED 2026-12-20 run 50672377126: at +20% Andrew spoke 0.24 s a word and 9 of 10 films came out 34-39 s (rule 40-60). +0% = about 0.29 s a word, Bella's measured pace
SPEED = float(os.environ.get('HT3D_SPEED', '0.90'))   # measured on click_pen with Adam alone: 0.86 = 3.25 words a second, 0.78 = 2.74
FX = os.environ.get('HT3D_FX', '1') != '0'
FX_CHAIN = ('asetrate=24000*1.03,aresample=24000,atempo=1/1.03,equalizer=f=3200:t=q:w=1.0:g=3.5,'
            'equalizer=f=180:t=q:w=1.0:g=-1.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3')


def voice_of(k, spec):
    """'am_adam' -> that voice. 'am_adam:0.65+am_fenrir:0.35' -> a weighted mix of Kokoro voice styles."""
    if '+' not in spec and ':' not in spec: return spec
    mix = None
    for part in spec.split('+'):
        name, _, w = part.partition(':'); s = k.get_voice_style(name.strip()) * float(w or 1)
        mix = s if mix is None else mix + s
    return mix


def brighten(x, sr):
    """The option 4 sound. Same length out as in, so timeline.json stays true."""
    if not FX: return x
    import shutil, subprocess, tempfile
    if not shutil.which('ffmpeg'): raise SystemExit('ffmpeg is missing: the permanent voice needs it for its brightened sound. Install ffmpeg in this job; do not ship a film in a different-sounding voice.')
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a.wav', Path(d) / 'b.wav'; sf.write(a, x, sr)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(a), '-af', FX_CHAIN, str(b)], check=True)
        y, _ = sf.read(b, dtype='float32')
    y = y[:len(x)] if len(y) >= len(x) else np.concatenate([y, np.zeros(len(x) - len(y), np.float32)])
    return y / max(1.0, float(np.abs(y).max()) / 0.97)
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


def edge_say(text, sr=24000):
    """Andrew (free edge-tts) -> float32 at sr. Retries; raises if Microsoft gives no audio."""
    import asyncio, subprocess, time, edge_tts
    async def one(v):
        c = edge_tts.Communicate(text, v, rate='%+d%%' % EDGE_RATE, pitch='+2Hz'); b = bytearray()
        async for ch in c.stream():
            if ch['type'] == 'audio': b += ch['data']
        if not b: raise RuntimeError('no audio')
        return bytes(b)
    last = None
    for a in range(5):
        for v in EDGE_VOICES:
            try:
                mp3 = asyncio.run(one(v))
                r = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ar', str(sr), '-ac', '1', '-f', 'f32le', 'pipe:1'], input=mp3, capture_output=True, check=True)
                return np.frombuffer(r.stdout, np.float32).copy()
            except Exception as e: last = e
        time.sleep(3 + 6 * a)
    raise RuntimeError('edge voice failed: ' + str(last)[:200])


def script_words_max():
    """The How It Ticks word limit from systems/howitticks/rules.yml (script_words_max). 0 when it cannot be read."""
    import re as _re
    try:
        m = _re.search(r'^script_words_max:\s*(\d+)', (Path(__file__).resolve().parent.parent / 'systems' / 'howitticks' / 'rules.yml').read_text(), _re.M)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def main(script, out, assets=None):
    sc = json.loads(Path(script).read_text()); BEATS = [(b['action'], b['say']) for b in sc['beats']]; TITLE = sc.get('title', '')
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    assets = Path(assets or out); assets.mkdir(parents=True, exist_ok=True)
    engine = ENGINE
    # 2026-12-20 6:23 PM CT owner: every How It Ticks film opens like our viral Shorts (the surprising thing at once),
    # never with a question opener; card #176 (fridge door) reached him opening "Why does a fridge door stay shut?".
    import re as _re
    first = BEATS[0][1] if BEATS else ''
    if _re.match(r"^\s*(why|how|what|did|do|does|is|are|can|could|would|ever|have)\b", first, _re.I) and not sc.get('style_test') \
            and not str(sc.get('topic', '')).startswith('stage_'):
        sys.exit('OPENING RULE: the first line opens with a question ("%s"). Rewrite it to say the surprising thing at once.' % first[:70])
    # 2026-12-21 12:10 AM CT: LENGTH RULE. rules.yml script_words_max (170) was only a warning on the status page, so two
    # hook rewrites (pocket knife 172, thermos 178) reached the render queue over it. 145 to 162 words gave 44.8 to 49.9 s
    # films (measured 2026-12-19). Now the voice step, which every render and re-voice passes, refuses a longer script.
    # Exempt: style_test and stage_* scripts (as for the opening rule), and a script carrying "length_exempt" with its reason
    # (the tape measure showcase, 191 words, owner-approved for its final render, and the vacuum v2 style test, 192).
    _max = script_words_max()
    _n = len(' '.join(str(b) for _, b in BEATS).split())
    if _max and _n > _max and not sc.get('style_test') and not sc.get('length_exempt') and not str(sc.get('topic', '')).startswith('stage_'):
        sys.exit('LENGTH RULE: the script has %d spoken words, the rule is at most %d (systems/howitticks/rules.yml). Trim it before voicing.' % (_n, _max))
    if engine == 'edge':
        last = None
        for a in range(4):   # 2026-12-20: always Andrew. A passing Microsoft hiccup must not turn a film into Bella.
            try: edge_say('Okay.'); last = None; break
            except Exception as e: last = e; time.sleep(20 * (a + 1))
        if last is not None:
            if os.environ.get('HT3D_ALLOW_BELLA') == '1':
                print('ANDREW VOICE FAILED, using the parked Bella voice because HT3D_ALLOW_BELLA=1:', str(last)[:200], flush=True); engine = 'kokoro'
            else:
                sys.exit('ANDREW VOICE FAILED after 4 tries (%s). Not falling back to Bella (owner 2026-12-20: always Andrew); run again later.' % str(last)[:160])
    K = {}
    def speak(text):
        if engine == 'edge': return edge_say(text), 24000
        if not K:
            for name in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
                if not (assets / name).is_file():
                    urllib.request.urlretrieve(BASE + name, assets / name)
            from kokoro_onnx import Kokoro
            K['k'] = Kokoro(str(assets / "kokoro-v1.0.int8.onnx"), str(assets / "voices-v1.0.bin")); K['v'] = voice_of(K['k'], globals()['VOICE'])
        return K['k'].create(text, voice=K['v'], speed=SPEED, lang="en-us")
    print('VOICE ENGINE', engine, ('Andrew +%d%%' % EDGE_RATE) if engine == 'edge' else globals()['VOICE'], flush=True)
    t, beats, parts, sr = LEAD, [], [], 24000
    parts.append(np.zeros(int(LEAD * sr), np.float32))
    build = sc.get('style') == 'build'   # 2026-12-15 build-from-zero style: each sentence voiced alone, so captions know its exact time
    for i, (action, say) in enumerate(BEATS):
        sents = []
        if build:
            import re
            chunks = [c for c in re.split(r'(?<=[.!?])\s+', say.strip()) if c]; pieces = []; tt = t
            for j, c in enumerate(chunks):
                a, sr = speak(c); a = flow(a, sr)
                sents.append({"say": c, "start": round(tt, 3), "end": round(tt + len(a) / sr, 3)}); pieces.append(a); tt += len(a) / sr
                if j < len(chunks) - 1: pieces.append(np.zeros(int(SENT_GAP * sr), np.float32)); tt += SENT_GAP
            audio = np.concatenate(pieces)
        else:
            audio, sr = speak(say)
            audio = flow(audio, sr)
        audio = np.asarray(audio, np.float32); dur = len(audio) / sr
        end = t + dur + (TAIL if i == len(BEATS) - 1 else GAP)
        beats.append({"action": action, "say": say, "start": round(t, 3), "voice_end": round(t + dur, 3), "end": round(end, 3)})
        if sents: beats[-1]["sents"] = sents
        parts += [audio, np.zeros(int((end - t - dur) * sr), np.float32)]
        t = end
    sf.write(out / "voice.wav", brighten(np.concatenate(parts).astype(np.float32), sr), sr)
    (out / "timeline.json").write_text(json.dumps({"topic": sc.get("topic"), "title": TITLE, "fps": 24, "seconds": round(t, 3), "voice_engine": engine, "beats": beats}, indent=1))
    print(f"VOICE {t:.1f} s, {sum(len(s.split()) for _, s in BEATS)} words")


if __name__ == "__main__":
    main(*sys.argv[1:])
