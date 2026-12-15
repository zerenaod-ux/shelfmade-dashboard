"""Geary Town (2026-12-15): join the rendered film with the voices, the music and the sound effects.
No running subtitles (owner rule; big lesson words like "5" are part of the 3D scene, not captions).
The film is rendered at 1280x720 on twos (every other frame, held for 2 frames: classic toy animation) and is
upscaled here to 1920x1080. Loudness is set to -16 LUFS (true peak -1.5 dB).
Usage: python kids_engine/mux.py film.mp4 voice.wav timeline.json out.mp4"""
import json, subprocess, sys, tempfile
from pathlib import Path

import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kids_engine import sound  # noqa: E402

SIZE = (1920, 1080)


def loudnorm_2pass(wav, target=-16.):
    """2026-12-15: one-pass loudnorm left ep003 at -18.1 LUFS (check wants -18..-13). Measure first, then apply."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', f'loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    try:
        m = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
        return (f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError):
        return f'loudnorm=I={target}:TP=-1.5:LRA=11'


def main(film, voice, timeline, out):
    tl = json.loads(Path(timeline).read_text()); v, sr = sf.read(voice, dtype='float32')
    if v.ndim > 1: v = v.mean(1)
    mixed = sound.mix(tl, v, sr)
    wav = Path(tempfile.mkdtemp()) / 'mix.wav'; sf.write(wav, mixed, sound.SR)
    w, h = SIZE
    af = loudnorm_2pass(str(wav))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', film, '-i', str(wav), '-map', '0:v', '-map', '1:a',
                    '-vf', f'scale={w}:{h}:flags=lanczos,fps=24,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '18', '-af', af, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k',
                    '-t', '%.3f' % tl['seconds'], '-movflags', '+faststart', out], check=True)
    print('MUXED', out)


if __name__ == '__main__':
    main(*sys.argv[1:5])
