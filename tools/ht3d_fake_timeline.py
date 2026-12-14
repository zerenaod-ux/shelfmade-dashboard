"""Quick CPU checks (2026-12-14): a timeline.json from a script without the voice, using about 3.15 words a second,
so a scene can be checked before any GPU or voice run. Usage: python3 tools/ht3d_fake_timeline.py scripts/ht3d/<t>.json out.json"""
import json, sys
s = json.load(open(sys.argv[1])); t = .35; beats = []
for i, b in enumerate(s['beats']):
    d = len(b['say'].split()) / 3.15; end = t + d + (.8 if i == len(s['beats']) - 1 else .55)
    beats.append({'action': b['action'], 'say': b['say'], 'start': round(t, 3), 'voice_end': round(t + d, 3), 'end': round(end, 3)}); t = end
json.dump({'topic': s['topic'], 'fps': 24, 'seconds': round(t, 3), 'beats': beats}, open(sys.argv[2], 'w'), indent=1)
print('FAKE', round(t, 1), 's', sum(len(b['say'].split()) for b in s['beats']), 'words')
