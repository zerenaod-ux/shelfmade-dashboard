# Doodles cut-out (puppet) test, 2026-12-14

Owner asked for one 40 to 50 second Doodles test with NO AI video (Modal and Kaggle movement looked bad).
The daily Doodles workflow stays disabled. This is a test only, nothing is posted.

## How it works
- Leo and Mia are cut once from an approved Doodles frame (release doodles-20261214-2011, 20.0 s), so faces
  and clothes are exactly the current look. Background removal: rembg isnet-general-use (CPU). The two are
  split by the gap between them, row by row.
- Each character = body layer + head layer (head polygon in `RIG`), with a neck stump under the jaw so a
  turning head never shows a gap. The jeans are extended downward so jumps and falls never show the frame cut.
- Motion is code: squash and stretch at the feet, lean, jump, fall, tiptoe bob, head tilt with a small delay.
- Face: blinks (skin-colored lids + lash line), wide shock eyes, raised brows, eye looks left/right, and a
  drawn open mouth (lips, teeth, tongue) driven by the loudness of each voice line (lip sync).
- Rooms: the same Doodles living room and kitchen with the characters inpainted out and softened (depth of
  field), a top-down rug floor, the office corner from reference-v1, and a speed-line chase plate.
- Sound: synthesized effects (tiptoes, boom, crickets, sad trombone, whoosh, thud, sparkle, sting, skid, boing,
  yelp). Voices: Qwen3-TTS 0.6B CustomVoice, the Doodles speakers (Leo = Ryan, Mia = Vivian), generated on a
  free GitHub CPU runner (`.github/workflows/doodles-cutout-voice.yml`, release doodles-cutout-voice-<run>),
  because Hugging Face is blocked from the review workspace. Every line is levelled to the same loudness;
  speech about -16 LUFS.

## Story (45.6 s, 18 shots, 4 lines)
Leo whispers "Shh. Watch this.", tiptoes, jumps "BOO!", Mia does not flinch ("I saw you in the window."),
Leo deflates and falls ("Best of three?" from the floor), Mia leans over him, he runs (chase), skids into the
kitchen where Mia is somehow already waiting, hides badly, peeks in the office, Mia pops up behind him, and it
loops back to the whisper.

## Run
`python doodles_engine/cutout/cutout_test.py <assets> <voices> out.mp4 [preview times]`
CPU only, about 2.5 minutes for 45 s. Cost: $0.

## Known weak spots
- Arms never move (they are part of the body layer); no walking legs (waist-up framing and bob instead).
- The drawn mouth is simpler than the 3D-rendered face; close-ups make it visible.
- Inpainted room areas show as soft blurred shapes when a character leaves its spot.
