"""MindLore CREATIVE test (owner 2026-12-14): narration with the same free voice the MindLore pipeline uses
(edge-tts, Microsoft Jenny, rate +12%, pitch +3Hz, see ml2d.py). Runs on a free GitHub runner because the review
workspace cannot reach the voice service. Writes <id>.wav (24 kHz mono) and timings.json (word start/end per line).
Usage: python mindlore_creative/voice_edge.py mindlore_creative/lines.json out"""
import asyncio, json, subprocess, sys, time
from pathlib import Path
import edge_tts

cfg = json.load(open(sys.argv[1])); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
V = cfg['voice']; timings = {}


async def one(text):
    try:
        com = edge_tts.Communicate(text, V['name'], rate=V['rate'], pitch=V['pitch'], boundary='WordBoundary')
    except TypeError:
        com = edge_tts.Communicate(text, V['name'], rate=V['rate'], pitch=V['pitch'])
    audio, words = bytearray(), []
    async for ch in com.stream():
        if ch['type'] == 'audio': audio += ch['data']
        elif ch['type'] == 'WordBoundary':
            words.append({'w': ch['text'], 's': ch['offset'] / 1e7, 'e': (ch['offset'] + ch['duration']) / 1e7})
    return bytes(audio), words


for ln in cfg['lines']:
    for attempt in range(5):
        try:
            audio, words = asyncio.run(one(ln['text'])); break
        except Exception as e:
            print('retry', attempt, str(e)[:160], flush=True); time.sleep(3 + attempt * 3)
    mp3 = out / (ln['id'] + '.mp3'); mp3.write_bytes(audio)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp3), '-ar', '24000', '-ac', '1', '-c:a', 'pcm_s16le', str(out / (ln['id'] + '.wav'))], check=True)
    mp3.unlink(); timings[ln['id']] = words
    print('voice', ln['id'], len(words), 'words', flush=True)
(out / 'timings.json').write_text(json.dumps(timings, indent=1))
print('done')
