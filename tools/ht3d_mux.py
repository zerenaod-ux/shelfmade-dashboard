"""How It Ticks 3D (owner 2026-12-14): join the Blender film, the narration and big readable captions.
Captions are short phrases (up to 3 words, sized to fit the width) timed inside each spoken line; the hook title shows for the first seconds.
Usage: python tools/ht3d_mux.py film.mp4 voice.wav timeline.json out.mp4"""
import re, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path

# Owner rule (2026-12-11, again 2026-12-14): How It Ticks videos carry NO subtitles or title text. The motion itself must
# grab people in the first 1 to 2 seconds. HT3D_CAPTIONS=1 brings the captions back (same switch idea as CE_SPEECH_CAPTIONS).
CAPTIONS = os.environ.get("HT3D_CAPTIONS") == "1"
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def phrases(text, n=3):
    w = text.split(); out, cur = [], []
    for x in w:
        cur.append(x)
        if len(cur) >= n or x[-1] in '.!?:,':
            out.append(' '.join(cur)); cur = []
    if cur: out.append(' '.join(cur))
    return out


LOUD = float(os.environ.get('HT3D_LUFS', '-14'))   # owner 2026-12-19 9:37 PM CT, about Bella on the showcase film: "make her sound a
# little louder ... it's too low". Films measured -18.7 to -19.2 LUFS (ffmpeg ebur128) that day; ShelfMade was -16.6.
# -14 is the level YouTube plays at, so the film is neither turned down nor quieter than the videos around it.


def louder(wav):
    """Bring the finished sound track (voice + part sounds) to LOUD by one fixed gain, with a limiter so peaks do not clip.
    One gain for the whole film keeps the balance of voice and sounds as mixed. Returns the new file, or the old one if
    the level cannot be measured (never blocks a film)."""
    try:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
        cur = float(re.findall(r'I:\s*(-?[\d.]+) LUFS', r.stderr)[-1])
        gain = max(-6.0, min(12.0, LOUD - cur))
        out = str(Path(tempfile.mkdtemp()) / 'loud.wav')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.79:attack=5:release=60:level=false', out], check=True)
        print(f'LOUDNESS {cur:.1f} LUFS -> target {LOUD:.0f} (gain {gain:+.1f} dB)')
        return out
    except Exception as e:
        print('loudness not changed:', str(e)[:100]); return wav


def main(film, voice, timeline, out):
    tl = json.loads(Path(timeline).read_text()); d = Path(tempfile.mkdtemp()); filters, k = [], 0
    def text(t, a, b, y, size, box=True):
        nonlocal k
        f = d / f'c{k}.txt'; f.write_text(t); k += 1
        filters.append(f"drawtext=fontfile={FONT}:textfile={f}:fontcolor=white:fontsize={size}:borderw=5:bordercolor=black@0.9"
                       f":x=(w-text_w)/2:y={y}:enable='between(t,{a:.2f},{b:.2f})'")
    if os.environ.get('HT3D_FOLEY', 'on') != 'off':
        # owner 2026-12-14: the machine sounds (tick, clack, hum) the old engine had; made from the film's own motion
        mixed = str(Path(tempfile.mkdtemp()) / 'mix.wav'); mo = Path(film).with_name('motion.json')
        if mo.is_file():   # 2026-12-14 owner: each part its own sound, from the scene's real part motion
            subprocess.run([sys.executable, str(Path(__file__).with_name('ht3d_parts_foley.py')), str(mo), voice, mixed], check=True)
        else:              # fallback: sounds from the picture's motion (three regions)
            subprocess.run([sys.executable, str(Path(__file__).with_name('ht3d_foley.py')), film, voice, mixed], check=True)
        voice = mixed
    # 2026-12-20 D3 SOUND IDENTITY: three-note signature at start and end, a whoosh on every cut, a quiet music bed per mood
    # that ducks under the voice; all made with code (tools/ht3d_identity.py). Layer measured 9.7 LU under the track on the
    # coaster test. HT3D_IDENTITY=off turns it off.
    try:
        import ht3d_identity
        _sp = Path(__file__).resolve().parents[1] / 'scripts' / 'ht3d' / (os.environ.get('HT3D_TOPIC', '') + '.json')
        _mood = json.loads(_sp.read_text()).get('mood', 'curious') if os.environ.get('HT3D_TOPIC') and _sp.is_file() else 'curious'
        voice = ht3d_identity.add(voice, timeline, str(Path(tempfile.mkdtemp()) / 'id.wav'), _mood)
    except Exception as _e:
        print('identity skipped:', str(_e)[:100])
    voice = louder(voice)
    sp = Path(__file__).resolve().parents[1] / 'scripts' / 'ht3d' / (os.environ.get('HT3D_TOPIC', '') + '.json')
    if os.environ.get('HT3D_TOPIC') and sp.is_file() and json.loads(sp.read_text()).get('captions') == 'words':
        # owner yes 2026-12-15: build-style test, one big word at a time timed per spoken sentence, part names in yellow
        subprocess.run([sys.executable, str(Path(__file__).with_name('ht3d_words_mux.py')), film, voice, timeline, str(sp), out], check=True)
        return
    if os.environ.get('HT3D_TOPIC') and sp.is_file() and json.loads(sp.read_text()).get('captions') == 'karaoke':
        # owner test 2026-12-14: the flat cartoon explainer look (word-by-word captions, keyword pop-ins, red X)
        subprocess.run([sys.executable, str(Path(__file__).with_name('ht3d_toon_mux.py')), film, voice, timeline, str(sp), out], check=True)
        return
    badge = os.environ.get('HT3D_BADGE') or tl.get('badge', '')
    if not badge and os.environ.get('HT3D_TOPIC'):
        sp = Path(__file__).resolve().parents[1] / 'scripts' / 'ht3d' / (os.environ['HT3D_TOPIC'] + '.json')
        if sp.is_file(): badge = json.loads(sp.read_text()).get('badge', '')
        # 2026-12-22 OPENING RULE: every film carries its title. The films written after Dec 15 had no badge in their script and went up bare.
        if not badge: badge = (os.environ['HT3D_TOPIC'].replace('_', ' ').title() + ' Secret')
    if not CAPTIONS and badge:
        # owner 2026-12-14: a short fancy title (3-4 words) at the top, the whole video. 2026-12-22: on from the first frame (it used to fade in over 0.4 s)
        png = str(Path(tempfile.mkdtemp()) / 'badge.png')
        subprocess.run([sys.executable, str(Path(__file__).with_name('ht3d_badge.py')), badge, png], check=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', film, '-loop', '1', '-i', png, '-i', voice, '-filter_complex',
                        '[1:v]format=rgba[b];[0:v][b]overlay=(W-w)/2:70:shortest=1[v]',
                        '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '160k', '-shortest', out], check=True)
        print('MUXED with title badge:', badge, out); return
    if not CAPTIONS:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', film, '-i', voice, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '160k', '-shortest', out], check=True)
        print('MUXED (no captions, owner rule)', out); return
    words = tl['title'].split(); half = (len(words) + 1) // 2
    text(' '.join(words[:half]), 0, 2.8, 150, 54); text(' '.join(words[half:]), 0, 2.8, 215, 54)
    for b in tl['beats']:
        ps = phrases(b['say']); total = sum(len(p) for p in ps); t = b['start']; span = b['voice_end'] - b['start']
        for p in ps:
            dt = span * len(p) / total; text(p, t, t + dt - .02, 'h*0.72', min(62, int(660 / (.64 * len(p))))); t += dt
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', film, '-i', voice, '-filter_complex', '[0:v]' + ','.join(filters) + '[v]',
                    '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '160k', '-shortest', out], check=True)
    print('MUXED', out)


if __name__ == '__main__':
    main(*sys.argv[1:5])
