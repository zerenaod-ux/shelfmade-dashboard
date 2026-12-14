# MindLore CREATIVE test (owner, 2026-12-14)

Owner's note: "MindLore is boring, there is less creativity." The story Short "Why Groups Make You Braver"
(release mindlore-story-20261214-1609) was mostly emoji and flat cards with subtitles. Owner approved one test
video (4:55 PM CT): a story acted out, live drawings, something new every 2 to 3 seconds, no subtitles, free.

Test only. The daily MindLore runs (mindlore-story-short.yml, live_demo.py, ml2d.py) never call these files.

## Files
- `mindlore_creative/lines.json`: the story script (11 lines) and the voice settings.
- `mindlore_creative/voice_edge.py` + `.github/workflows/mindlore-creative-voice.yml`: the same free voice MindLore
  uses (edge-tts, Microsoft Jenny, rate +12%, pitch +3Hz), made on a free GitHub runner because this workspace
  cannot reach the voice service. Saves a test release `mindlore-creative-voice-<run>` with the wavs and word times.
- `mindlore_creative/render.py`: the renderer (cairo vector drawing + OpenCV glow, CPU, about 2 minutes).
  `python mindlore_creative/render.py <voice_dir> <out.mp4>`; `ML_STILLS=0.1,3,6` renders check stills only.

## What it does
- Mo, a doodle character with a face (nervous, roaring, proud, worried, calm), acts the story: alone and shrinking
  under a spotlight, a crowd pops in and he roars, a 1965 chart (alone bar vs watched bar), running while eyes watch
  and a speed dial climbs, a brain that shifts gears, a 2006 brain scanner with a shock and a partner's hand, an
  alarm siren turned down by a volume knob, one storm cloud that splits into five small ones when shared, and the
  crowd's light threads into Mo's heart. The last second melts back into frame 1 (loop).
- Every drawing is drawn on by a glowing light pen, then keeps moving; neon paint splats spread behind new drawings.
- Camera: punch-ins on key words, shakes on big moments, a slow push-in in the scanner; transitions rotate page
  flip (with a lit page edge), whip pan and dive. Every event is timed to the narration's word times.
- No subtitles: only the MINDLORE mark and a 3 to 4 word title pill at the top. Neon floor fills the bottom.
- Sound: voice normalised to -16 LUFS, synthesized pops, whooshes, booms, a zap, an alarm and a soft ducked bed.
- Facts kept accurate: Zajonc 1965 (social facilitation: watched people do well-practised tasks faster); Coan 2006
  (holding a partner's hand lowered the brain's threat response while waiting for a mild shock). No invented numbers.

## Result (Dec 14)
36 s, 1080x1920, 30 fps, -16.5 LUFS, peak -1.4 dB. Cost $0. Self-review rounds: 7.5, 8.5, then about 9 out of 10.

## Round 4 (Dec 14, final file /home/claude/MindLore_creative_final.mp4)
- Mo is no longer a stick figure: hoodie with volume (rounded torso, shaded side, hood collar and strings, zip,
  pocket, waistband), sleeves and navy trousers drawn as tubes with a highlight, white sneakers, hands with a thumb,
  ears, hair with shine strands, one outline weight everywhere.
- Lip sync: Mo's mouth opens with the narration loudness every frame (RMS per frame, fast open, slower close,
  small flutter). A fixed roar face keeps its open mouth.
- Scanner scene lands already moving: the ring draws in 0.6 s, a scan beam sweeps inside it, the bed is already
  sliding in, and the camera drifts in slowly before the push-in.
- Storm scene is busy before the split: four lightning strikes hit beside Mo with a sky flash and sparks, heavy rain
  across the frame splashing on the floor, wind streaks, Mo shivering.
- Checked with a frame strip every 1 s (pacing), a lip-sync close-up of 10 consecutive frames, and audio levels.
36 s, -16.5 LUFS, peak -1.4 dB, $0. Honest rating about 9.5 out of 10.
