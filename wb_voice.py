"""Expressive narration for whiteboard videos (free edge-tts). Every sentence is spoken on its own with its own energy:
hook = punchy, question = rising, exclamation = fast and loud, order/suggestion = firm, ending = warm and slower; small human pauses between sentences.
run(panels, work) -> (timings per panel [{'tokens','duration'}], wav paths)."""
import asyncio, json, re, subprocess, wave
from pathlib import Path
import numpy as np

SR = 24000
VOICES = ['en-US-AndrewMultilingualNeural', 'en-US-AndrewNeural', 'en-US-GuyNeural', 'en-US-JennyNeural']
import os as _os
BASE_RATE = int(_os.environ.get('WB_EDGE_RATE', '14'))   # percent faster than normal. Was 14 until 2026-12-20; raised with the
# return to Andrew (owner 1:51 PM CT Dec 20: Bella "is very not interesting, Andrew is more interesting", keep the energy
# rules we gave Bella). Target pace = Bella's measured 0.29-0.32 s a word. Measured value is written in shelfmade/rules.yml.
E_FX = _os.environ.get('WB_EDGE_FX', '0') == '1'   # 2026-12-20: Bella's brightness chain (K_FX below) on Andrew. ShelfMade's workflow turns it on;
# defaults stay as before so whiteboard-video.yml (the other user of this file) does not change
ORDER = re.compile(r"^(start|stop|do|don't|pick|try|move|open|set|write|put|make|keep|save|take|use|check|look|ask|tell|give|go|build|plan|cut|skip|never|always|remember|imagine|picture|think)\b", re.I)


def prosody(s, i, n, first_panel):
    """Return (rate %, pitch Hz, volume %, pause seconds after) for one sentence."""
    t = s.strip(); rate, pitch, vol, pause = BASE_RATE, 3, 4, 0.22
    if t.endswith('?'): rate, pitch, vol, pause = BASE_RATE - 2, 10, 6, 0.38      # real question: voice lifts, then a beat
    elif t.endswith('!'): rate, pitch, vol, pause = BASE_RATE + 8, 8, 12, 0.30    # excited
    elif ORDER.match(t) or re.search(r'\b(today|right now|this week|tonight)\b', t, re.I): rate, pitch, vol, pause = BASE_RATE + 2, 1, 10, 0.34   # firm suggestion/order
    elif re.search(r'\d', t): rate, pitch, vol = BASE_RATE + 4, 5, 8                 # numbers get punch
    if first_panel and i == 0: rate, pitch, vol, pause = BASE_RATE + 8, 6, 12, 0.35   # hook: grab in 3 seconds
    if i == n - 1: rate, pitch, vol, pause = rate - 6, max(-2, pitch - 4), vol, 0.12  # panel ending: warmer, slower
    if re.search(r'\b(but|then|suddenly|except|until)\b', t, re.I) and not t.endswith(('?', '!')): pitch += 2
    return rate, pitch, vol, pause


async def _one(text, voice, rate, pitch, vol):
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate='%+d%%' % rate, pitch='%+dHz' % pitch, volume='%+d%%' % vol, boundary='WordBoundary')
    audio, words = bytearray(), []
    async for ch in com.stream():
        if ch['type'] == 'audio': audio += ch['data']
        elif ch['type'] == 'WordBoundary': words.append((ch['text'], ch['offset'] / 1e7, (ch['offset'] + ch['duration']) / 1e7))
    if not audio: raise RuntimeError('no audio')
    return bytes(audio), words


def _pcm(mp3):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-ar', str(SR), '-ac', '1', '-f', 's16le', 'pipe:1'], input=mp3, capture_output=True)
    if r.returncode: raise RuntimeError('decode failed')
    return np.frombuffer(r.stdout, np.int16)


def _say(text, voice, pr):
    last = None
    for a in range(7):   # 2026-11-24: Microsoft's free voice sometimes answers 'No audio' for minutes; wait longer before giving up
        try: return asyncio.run(_one(text, voice, *pr))
        except Exception as e:
            last = e; import time; time.sleep(3 + 8 * a)
    raise RuntimeError('voice failed: ' + str(last)[:200])


# ---- 2026-12-19: the How It Ticks voice for ShelfMade (owner: "can you make shelfmade to use the same as well the voice").
# Same recipe as tools/ht3d_voice.py: Kokoro af_bella (first pick that morning was am_adam 65% + am_fenrir 35%), speed 0.90, pitch up 3%, presence lift, light
# compression. Free, runs on the job's own CPU. Switch: WB_VOICE_ENGINE=kokoro.
# 2026-12-20 REVERSED for ShelfMade: owner 1:51 PM CT, Bella "is very not interesting, Andrew is more interesting".
# ShelfMade is back on the Microsoft Andrew voice above, with Bella's energy (faster rate, the same brightness chain,
# -14 LUFS). Bella is now PARKED for ShelfMade, not deleted: WB_VOICE_ENGINE=kokoro brings it back, and it is the
# automatic fallback when the Microsoft service fails.
# One real difference: Microsoft's voice reports when each word is spoken; Kokoro does not. Word times here are
# ESTIMATED inside each sentence from word length (sentence start and end are exact). The drawing follows these times.
K_BASE = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/'
K_MIX = (('af_bella', 1.0),); K_SPEED = 0.90   # 11:28 AM CT the owner changed the pick from the Adam + Fenrir mix to Bella, same treatment. Parked mix: (('am_adam', 0.65), ('am_fenrir', 0.35))
K_FX = ('asetrate=24000*1.03,aresample=24000,atempo=1/1.03,equalizer=f=3200:t=q:w=1.0:g=3.5,'
        'equalizer=f=180:t=q:w=1.0:g=-1.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=3')
_K = {}


def _kokoro():
    if 'k' not in _K:
        import os, urllib.request
        from kokoro_onnx import Kokoro
        d = Path(os.environ.get('KOKORO_DIR') or (Path.home() / '.cache' / 'kokoro')); d.mkdir(parents=True, exist_ok=True)
        for name in ('kokoro-v1.0.int8.onnx', 'voices-v1.0.bin'):
            if not (d / name).is_file(): urllib.request.urlretrieve(K_BASE + name, d / name)
        k = Kokoro(str(d / 'kokoro-v1.0.int8.onnx'), str(d / 'voices-v1.0.bin'))
        _K['k'] = k; _K['v'] = sum(k.get_voice_style(n) * w for n, w in K_MIX)
    return _K['k'], _K['v']


def word_times(text, dur):
    """Estimated (word, start, end) inside one sentence of length dur: longer words and words before a comma take longer."""
    ws = text.split()
    if not ws: return []
    wt = [len(re.sub(r"[^A-Za-z0-9']", '', w)) + 1.5 + (2.0 if w[-1:] in ',;:' else 0.0) for w in ws]
    tot = sum(wt); out, t = [], 0.0
    for w, x in zip(ws, wt):
        d = dur * x / tot; out.append((w, t, t + d * 0.9)); t += d
    return out


def _say_kokoro(text, pr):
    k, v = _kokoro(); rate, pitch, vol = pr
    speed = min(1.05, max(0.80, K_SPEED * (1 + (rate - BASE_RATE) / 100.0)))   # the same per-sentence energy rules as above
    a, sr = k.create(text, voice=v, speed=speed, lang='en-us'); a = np.asarray(a, np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]
    if len(nz): a = a[max(0, nz[0] - int(.03 * sr)): nz[-1] + int(.04 * sr)]
    fr = int(.01 * sr); keep, run = [], 0
    for j in range(0, len(a), fr):   # cap pauses inside the sentence at 0.22 s
        run = run + 1 if np.abs(a[j:j + fr]).max() < 0.01 else 0
        if run <= 22: keep.append(a[j:j + fr])
    a = np.concatenate(keep) if keep else a
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', 'pipe:0', '-af', K_FX,
                        '-ar', str(SR), '-ac', '1', '-f', 's16le', 'pipe:1'], input=a.astype('<f4').tobytes(), capture_output=True)
    if r.returncode or not r.stdout: raise RuntimeError('kokoro fx failed')
    pcm = np.frombuffer(r.stdout, np.int16)
    gain = min(1.0, 0.82 * (1 + vol / 100.0)) * 32767.0 / max(1, int(np.abs(pcm).max()))
    pcm = np.clip(pcm.astype(np.float32) * gain, -32767, 32767).astype(np.int16)
    return pcm, word_times(text, len(pcm) / SR)


def run_kokoro(panels, work):
    work = Path(work); print('voice: kokoro ' + '+'.join(n for n, _ in K_MIX) + ' (How It Ticks voice)', flush=True)
    timings, wavs = [], []
    for pi, p in enumerate(panels):
        sents = [s['say'] for s in p['sentences']]; chunks, tokens, t = [], [], 0.0
        for i, s in enumerate(sents):
            rate, pitch, vol, pause = prosody(s, i, len(sents), pi == 0)
            pcm, words = _say_kokoro(s, (rate, pitch, vol)); pause = min(pause, 0.16)   # steady flow, like the reference
            for w, a, b in words: tokens.append({'text': w, 'start': t + a, 'end': t + b})
            chunks += [pcm, np.zeros(int(pause * SR), np.int16)]; t += len(pcm) / SR + pause
        data = np.concatenate(chunks) if chunks else np.zeros(SR, np.int16)
        wav = work / ('p%02d.wav' % pi)
        with wave.open(str(wav), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.astype('<i2').tobytes())
        timings.append({'tokens': tokens, 'duration': len(data) / SR}); wavs.append(str(wav))
        (work / ('p%02d.json' % pi)).write_text(json.dumps(timings[-1]))
    return timings, wavs


def _energy(pcm):
    """Bella's treatment on Andrew: pitch up 3% with the length kept (so word times stay true), presence lift, light
    compression. Same chain as K_FX / tools/ht3d_voice.py FX_CHAIN."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-af', K_FX,
                        '-ar', str(SR), '-ac', '1', '-f', 's16le', 'pipe:1'], input=pcm.astype('<i2').tobytes(), capture_output=True)
    if r.returncode or not r.stdout: return pcm
    out = np.frombuffer(r.stdout, np.int16)
    peak = max(1, int(np.abs(out).max()))
    return np.clip(out.astype(np.float32) * min(1.0, 0.89 * 32767.0 / peak), -32767, 32767).astype(np.int16) if peak > 29000 else out


def pick_voice():
    import os, time
    if os.environ.get('WB_VOICE'): return os.environ['WB_VOICE']
    # 2026-12-20 8:00 PM CT ANDREW ONLY for ShelfMade (E_FX is set only by ShelfMade's workflow): the two Andrew voices, 3 tries
    # each with growing waits (5, 15, 30 s). Guy and Jenny are PARKED as backups for ShelfMade (owner: Andrew, never Bella or
    # another voice); other users of this file (whiteboard-video.yml) keep them.
    voices = VOICES[:2] if (E_FX or os.environ.get('WB_ANDREW_ONLY') == '1') else VOICES
    for v in voices:
        for a in range(3 if v.startswith('en-US-Andrew') else 1):   # stay with the brand voice: retry it before ever using a backup
            try:
                asyncio.run(_one('Okay, here we go.', v, 10, 0, 0)); return v
            except Exception:
                time.sleep((5, 15, 30)[a])
    raise RuntimeError('no edge voice available')


def _mark_fallback(work, why):
    """2026-12-20: a Bella build is marked so the review job never auto-approves it, the card says it needs a re-voice in
    Andrew, and the booking gate (systems/shared/voice_gate.py) refuses to book it."""
    try:
        (Path(work).parent / 'VOICE_FALLBACK.txt').write_text('Bella fallback, needs a re-voice in Andrew. Microsoft voice failed: %s\n' % why[:200])
    except Exception: pass


def run(panels, work, voice=None):
    import os
    if os.environ.get('WB_VOICE_ENGINE', 'edge') == 'kokoro' and not voice:
        try: return run_kokoro(panels, work)
        except Exception as e: print('KOKORO VOICE FAILED, using the parked Microsoft voice for this video:', str(e)[:200], flush=True)
    work = Path(work)
    if not voice:
        try: voice = pick_voice()
        except Exception as e:   # 2026-12-20: Bella (Kokoro) is now the PARKED fallback for ShelfMade, so a dead Microsoft service never loses the day's video
            print('MICROSOFT VOICE FAILED, using the parked Bella voice for this video (marked: needs a re-voice):', str(e)[:200], flush=True)
            _mark_fallback(work, str(e)); return run_kokoro(panels, work)
    try:
        return _run_edge(panels, work, voice)
    except RuntimeError as e:   # 2026-12-20: Andrew failed mid-video (after 7 tries on one sentence): Bella, marked, never auto-approved
        print('MICROSOFT VOICE FAILED MID-VIDEO, using the parked Bella voice (marked: needs a re-voice):', str(e)[:200], flush=True)
        _mark_fallback(work, str(e)); return run_kokoro(panels, work)


def _run_edge(panels, work, voice):
    print('voice:', voice, '| rate +%d%% | energy fx %s' % (BASE_RATE, 'on' if E_FX else 'off'), flush=True)
    timings, wavs = [], []
    for pi, p in enumerate(panels):
        sents = [s['say'] for s in p['sentences']]; chunks, tokens, t = [], [], 0.0
        for i, s in enumerate(sents):
            rate, pitch, vol, pause = prosody(s, i, len(sents), pi == 0)
            mp3, words = _say(s, voice, (rate, pitch, vol)); pcm = _pcm(mp3)
            if E_FX: pcm = _energy(pcm)
            for w, a, b in words: tokens.append({'text': w, 'start': t + a, 'end': t + b})
            gap = np.zeros(int(pause * SR), np.int16); chunks += [pcm, gap]; t += len(pcm) / SR + pause
        data = np.concatenate(chunks) if chunks else np.zeros(SR, np.int16)
        wav = work / ('p%02d.wav' % pi)
        with wave.open(str(wav), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.astype('<i2').tobytes())
        timings.append({'tokens': tokens, 'duration': len(data) / SR}); wavs.append(str(wav))
        (work / ('p%02d.json' % pi)).write_text(json.dumps(timings[-1]))
    return timings, wavs
