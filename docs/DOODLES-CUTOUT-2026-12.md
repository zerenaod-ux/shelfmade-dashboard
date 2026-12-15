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

## Final version (after the owner's 4/10 review, 2026-12-14)
Code: `doodles_engine/cutout/rig.py` (the rig) and `doodles_engine/cutout/cutout_final.py` (the story).
Fixes:
- Neck: the head piece includes the neck down under the collar, and the collar fabric is drawn on top, so
  the joint is never visible. Head tilt is limited to 3 degrees around the base of the neck.
- Eyes: blinks slide the character's real upper lid and lash line down over the eye (lash line found per
  column and fitted to a smooth arc); wide eyes scale the real eye area by at most 6%; looks shift the real
  iris. Nothing is drawn, so size and place always match. Blinks stop at 78% closed (corners stay clean).
- Mouth: closed = the original frame. Open = the real lower lip and chin move down under the real mouth line
  (traced by hand), and the gap shows a mouth inside with top teeth and a tongue.
- Body: upper body bends at the waist (max 8 degrees, the hoodie hem hides the joint, hands travel with it);
  legs never slide: characters stay on their spots, travel is shown by the moving chase background.
- Backgrounds: characters stay in place in the cleaned rooms; floor, office and chase plates are clean.
- Floor shot: Leo at 0.85 scale, head near the middle.
- Mia's outer arm is a separate upper arm + forearm (small gestures only).
Limits that cut-outs from one frame cannot pass (why this is not a 10/10):
- Leo has no movable arm: his left arm is cut by the frame edge and his right arm is seen edge-on.
- No real walking legs and no head turns: the source is one front view, so there is no side or back to show.
- Faces keep their painted smiles; a frown or a shout needs a different drawing of the face.
- Bigger arm moves would show torso and hand areas that do not exist in the source frame.

## v3 (owner review 2026-12-14 17:27: "mouths open too small, they slide, too fast, action should follow the words")
Code: `doodles_engine/cutout/cutout_v3.py` (story), `rig.py` (real mouths), `mouthlib.py` (how the mouth library is
built), assets in `doodles_engine/cutout/assets/` (cut-outs, plates, `mouthlib.npz`). Voices: `lines_v3.json`, made
on a free GitHub runner (`doodles-cutout-voice.yml`, input `lines=lines_v3.json`).
- Real mouths: every mouth shape is a real frame of Leo or Mia talking. 13 Doodles releases were downloaded; the
  heads were aligned to the cut-out frame with ECC (affine), and 6 open levels per character were picked by the
  height of the mouth opening (Leo: the award-show episode, Mia: the dice episode, colour-matched and sharpened).
- The opening follows the voice frame by frame: closed between words, gain 0.6 to 0.85 on normal lines, 1.35 on
  the shout. Above 1 the widest real mouth is scaled open (taller, a bit wider), capped where the chin or nose
  would distort.
- Mia's outer arm no longer opens a hole when it moves: the jeans under the hand are filled.
- Walking: Leo walks into the hallway chest-up (legs out of frame) with a real step rhythm (rise on passing, drop
  on contact, shoulder sway, head counter-move, a footstep each contact), about 1.8 steps a second. In the living
  room both stay on their spots, so nobody glides.
- Timing: pauses before answers, holds after lines, slow turns; every cue is placed on the word it belongs to
  (onsets measured from the voice files): she looks at the kitchen on "kitchen", Leo shrinks on "the toast", jumps
  on "LEO!", breathes before "Okay", nods on each "Okay", closes his eyes on "I'm calm", nods on "Cereal tomorrow".
- Smoke drifts in behind them when the kitchen is "smoking"; a red alarm light pulses and beeps on "the alarm".
Story (41.4 s, loops): Leo walks in proud, "I made breakfast for Mia." / Mia: "Leo. Why is the kitchen smoking?" /
Leo looks, pause: "That's... the toast." / alarm, Mia: "LEO! The alarm!" / Leo breathes: "Okay. Okay. I'm calm." /
silence / Mia: "Cereal tomorrow?" / Leo: "Cereal tomorrow." / both nod.
Limits still there (see the owner report): Leo has no movable arm; walking is chest-up only (no feet in the
source); Mia's widest real mouth is a flat dark slit in her source frames; faces keep their painted smile shape.

## v4 (2026-12-14 night): "lost keys", 37 s
- Stills: free Kaggle FLUX.2 klein (stills only), 5 batches: poses for arms (point, scratch, arms up, cross, hip),
  frown, shout, laugh, grin, real blinks, 4 real mouth shapes per character. v4_assets.py aligns and cuts them out.
- cutout_v4.py: 5 places (hallway, sofa, kitchen, front door with the keys, hall), Leo walks in and walks over (camera
  tracks him waist-up, foot steps on each stride), Mia sits down on the sofa and gets up when Leo arrives, Mia strides in.
- Mouths: 2 frame switch into talking (no see-through double mouth), short dissolve between shapes, the whole lower face
  comes from the talking still so a smile crease never cuts off. Poses change with 0.24 s eased cross-fades.
- File: /home/claude/Doodles_cutout_v4.mp4 (37 s, 1080x1920, -16.3 LUFS). Daily Doodles stays disabled.
- Limits: no feet in shot (walking is waist-up), 4 mouth shapes plus closed, pose changes are dissolves, not in-betweens.

## Mouth fix (owner review 2026-12-14 11:11 PM: 9/10, "the chin, nose and around the mouth all move")
Cause: the talking mouth patch was a large soft oval that swapped in the lower face of the mouth stills (each still has
its own nose shape, chin and skin tone), so every word changed the nose and chin.
Fix in cutout_v4.py: a LIPS-ONLY mask (found from where the open mouths differ from the closed one, nothing above the
upper lip, the base smile line covered end to end) plus local skin matching (no grey cast). Used where it is clean:
Leo's main face (TIGHT_OK). Checked: Leo's nose, cheeks and chin stay still; only lips, teeth and tongue move.
Not yet: Mia and Leo's other poses keep the wide mask, because their talking mouth stills were made only from the
neutral face (Mia's base face smiles, so a lips-only patch leaves her smile line beside the open mouth).
Next step for 10/10: make talking mouth stills for each pose (and a smiling set for Mia) with the free stills kernel,
then add those poses to TIGHT_OK.

## Per-pose talking mouths (2026-12-15, 1 AM): lips only on every pose
* 32 new stills on Kaggle (free, run 49472571403, release doodles-stills-49472571403, jobs stills_jobs6.json): for each
  pose Leo and Mia talk in (Leo frown, point, scratch, grin; Mia cross, frown, hip, and a SMILING main-face set), the
  mouth shapes oh / eh / ah / AH, each made from that pose's own face. Copy them into the v4 assets folder.
* cutout_v4.py now loads a mouth set per pose ({who}_{pose}_m1/m2/m3/mo_0.png) and uses the lips-only mask on all of
  them. Alignment locks on the skin around the mouth (nose, cheeks, chin), because the stills move the head 20 to 35 px
  and change the eyes. A set whose mouth never opens is skipped (the pose then borrows the main set). Mia's smiling
  wide-AH still came out jagged and is dropped (DROP_LEVELS); her widest smiling mouth is "ah".
* Checked: every pose opens cleanly; nose, cheeks and chin stay the pose's own. Test video Doodles_cutout_v5.mp4 (37 s).

## Owner verdict on v5 and the new direction (2026-12-15 6:50 AM CT)
Naod: the mouths look fake and ugly, the chin still moves, mouth sizes jump, movement gets stuck, the sound is ugly. Start over
with a new story, simple and normal movement, and do not waste anything on movement that cannot work.
Decision (mine, Naod said "you take all the responsibility"): stop the talking-mouth cut-out. New STORYBOOK style
(doodles_engine/storybook/make.py): a narrator tells the story, Leo and Mia act it in real Doodles-look stills (free Kaggle
FLUX.2 klein, stills only: stills_jobs7.json cafe master, stills_jobs8.json 8 acting shots), nobody talks on screen, the camera
glides slowly, characters breathe, cuts land on the words. Sound: Kokoro af_heart narrator + Geary Town's soft music, no synth
effects. First story: "The last cookie" in a cafe.

## STORYBOOK is the Doodles style now (owner 2026-12-15 7:50 AM CT)
Naod approved "The Last Cookie" and made the storybook style permanent: "be very creative, tons of different stories,
different scenarios, different clothes and acting".
* The Last Cookie: queued for YouTube and Instagram today 12:00 PM CT and TikTok 2:00 PM CT (publish/approved-doodles.json,
  style creative, video on content-engine gh-pages videos/dd-storybook-20261215-lastcookie.mp4).
* Daily system: `.github/workflows/doodles-storybook.yml` (2:17 AM CT) + `doodles_engine/storybook/daily.py`:
  1. write: a free LLM writes a NEW story each day. Place (36), outfits (12 each), story kind (12) and season are picked
     so they do not repeat recent days (data/doodles/storybook-history.json keeps the last stories; recent titles are banned).
     8 to 10 narrator lines, 55 to 85 words, hook first shot, twist ending, every shot says what Leo and Mia act.
  2. stills: ONE Kaggle run (free): a master picture of Leo and Mia in that place and those clothes, then every acting
     shot as an edit of that master (stills_kernel.py `src_out`), plus a prop close-up for the hook.
  3. render: make.py (narrator, music, slow camera, cuts on words). A missing acting still falls back to the master.
  4. pack: release doodles-sb-<id> with final.mp4 + POST_THIS.txt + STYLE.txt=creative. review_publish.py opens the
     Doodles review card; Naod approves; publisher-doodles posts to YouTube, Instagram and TikTok (1 a day).

### Daily storybook tests, 2026-12-15 (all held out of the review app, honest reasons)
1. Snow Globe (LLM story): a logo on Mia's jacket, the globe "fell into the tree" but stayed on the table.
2. Glitter Badge (LLM): incoherent story, text on the close-up, a child mentioned who is not in the picture.
3. Skating (LLM): movement a still cannot show (skating, crashing), clothes not changed, sundress in snow.
4. Cocoa Spill (LLM): spill appears one shot early and then vanishes.
5. Umbrella v1 (hand-written bank story): the picture editor made two umbrellas and gave the open one to Leo; faces too young.
6. Umbrella v2: one umbrella now, but the editor holds it over BOTH of them, so the joke ("just for herself") breaks.
Fixes made: hand-written story bank first (bank.py, 14 stories), still-picture-only rules, no logos, season-fit clothes,
new clothes really used, props replace their old state, young adults. What still limits it: the free picture editor
(FLUX.2 klein) is weak when a PROP changes (umbrellas, boxes); expression and pose changes work well (The Last Cookie).
Rule for the bank from now: jokes carried by faces, poses and small hand-held props.
Every daily video goes to Naod's review card; nothing posts without his approval.
