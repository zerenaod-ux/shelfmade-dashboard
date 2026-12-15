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

## Round 5, v3 (Dec 14, owner review 5:27 PM CT: "9.5, make it 10")
File /home/claude/MindLore_creative_v3.mp4 (36 s, -16.5 LUFS, peak -1.4 dB, $0). Fixes:
- Mo's mouth no longer moves with the narrator (the narrator is not Mo). `LIPS['on'] = False`; his mouth opens only
  when he roars (stage and finale). The lip-sync code stays for a future story where Mo speaks.
- Scanner: Mo is drawn at 1.22 (was 0.72) on the bed, hands on his tummy, knees soft; when the shock threatens both
  knees pull up together (lying legs now bend the same way), and when the hand holds his, his foot taps relaxed.
- Crowd: every crowd member is now drawn with Mo's own drawer (hoodie, hands, sneakers, face, outline weight) with
  their own hair style (bun, curls, bob, crop), hair colour, skin tone and trousers (`CROWD_LOOK`), waving or with
  both arms up, each on its own blink/bob phase.
- Checked: frame strip every 1 s over the whole video, scanner close-ups at 17, 19.5, 21.5, 22.5, 23.5 s, loudness.

## Daily MindLore uses this look (owner yes 2026-12-14, 7:26 PM CT)
- `mindlore_creative/plan.py`: turns a daily story script (story_short.py output, unchanged writer and fact checks, the
  narration word for word) into a creative plan: one line per sentence, a beat tag per line, the scene order and the
  slots each scene acts out. No AI call, no new facts.
  - v3.1 (Dec 14 evening): only the hook plays on the stage, alone (3 to 4 s). A hook over 10 words is split at a comma or
    joining word into two quick shots; the second shot and the twist line play in the new `topic` scene. Only the last
    line plays the finale (loops to frame 1).
  - Topic object: `render.pick_icon(title, hook, theme, narration)` picks one of 21 neon icons by keyword (word starts
    only): blush_face, flame, lungs, speech, flower_jar, cloud_face, music, drop, clock, moon, cup, apple, heart, book,
    ear, eye, thermo, coin, people, bulb (fallback). The icon draws itself in Mo's thought bubble on the stage, then fills
    the `topic` scene where Mo reaches, is shocked at the twist word and cheers (paint splat, camera punch, waves).
  - Each middle line gets the best unused scene by its words: `lab65` study/year/research, `watched` speed/heart/time,
    `gearup` brain/mind/memory, `scanner` body/measure/flush, `alarm` stress/anxiety/calm, `storm` fear/sad/shame.
    No match: lab65, gearup, alarm, watched, storm, scanner in that order. Extra lines ride with the scene before them.
  - Title pill: the public title without Why/How and the emoji, at most 5 words; the font shrinks to fit.
- `render.py` is now a scene library: scenes read story slots (`SCENE_SLOTS`), the order comes from the plan, and an
  event whose word is not said falls at its usual place in the slot (`FRAC`). Year stamps show only when the line says a
  year. Sound effects play only for the scenes used. `python render.py <voice_dir> <out.mp4> <plan.json>`.
- `gh_story_short.py`: with the creative look on, each story is planned, voiced (`voice_edge.py`, the same edge-tts
  Jenny voice) and rendered with `render.py`. Any failure falls back to the live-demo look, then the old look, so posting
  never stops. Creative builds put `STYLE.txt` (creative) in the zip and list their title in
  `data/mindlore/creative-titles.json`.
- Review is unchanged: the build still goes to a `mindlore-story-*` release, then a review card; nothing posts without the
  normal approval.
- Creative first: `publisher.py creative_first()` posts approved creative videos before any older-style video still
  waiting (style=creative on the item, or the title list). Posts already in Buffer are never moved. Tests:
  `tests/test_mindlore_creative_daily.py`.

### Switch
- On by default: workflow env `MINDLORE_CREATIVE: ${{ vars.MINDLORE_CREATIVE || '1' }}`. Each run prints
  `MINDLORE_CREATIVE (effective) = 1` at the top of the build step (plus a run notice), and gh_story_short prints
  `MindLore look: ... -> creative=on|off` (that one also counts publish/guard.json).
- Switch back to the live-demo look: `gh variable set MINDLORE_CREATIVE --body 0` (repo zerenaod-ux/shelfmade-dashboard),
  or set `"mindlore_creative": false` in `publish/guard.json`.
- Test without touching the queue: run `mindlore-story-short` by hand with `test=true` (and `count`). It writes fresh
  stories, builds them in the creative look and uploads a `mltest-creative-*` release only: no review card, no post, no
  state commit.

## v3.2 (Dec 14, 8:15 to 9:00 PM CT): the topic runs through the whole video
- Mo carries a small badge of the story's object beside his shoulder in every middle scene (never over his face; off in
  the scanner, where he lies down). The brain-gears and alarm scenes, which have no Mo, show the badge in the corner.
- The object returns big above the crowd halfway through the last line, so the finale has a new beat.
- A long topic line gets a camera punch in the middle. The dive flash is softer (0.3 instead of 0.5).
- New icons: photo (old photos, nostalgia), mail (news, letters, inbox), leaf (nature, parks, plants), check (saying yes,
  agreeing, pressure). Priority fixes: meals before tired, "expression"/"face" = eye before "read" = book, "crave" no
  longer means food.
- Title pill: up to 6 words; small words (a, the, you, your...) dropped first; the last word (usually the topic) is kept;
  "3 pm" keeps its case.
- Tests: tests/test_mindlore_creative_daily.py (10 tests).
- Checked on test builds mltest-creative-20261215-0219, -0238, -0248 and the final one (1 s frame strips, loudness
  -16.4 to -16.7 LUFS, stage 2 to 3 s, effective MINDLORE_CREATIVE=1 printed in the log).

## Different opening in every video (owner 2026-12-14, 11:15 PM)
Naod approved the daily MindLore style (10/10) and asked that the first picture of every video be different, so the
channel does not look template-made (YouTube does not pay for mass-produced videos). `choose_opening(title)` in
`mindlore_creative/render.py` picks, from the title and the day:
* the setting: stage with spotlight and audience, rainy night window, sunrise over hills, neon city at night, or a glowing doorway;
* where Mo stands (left, middle, right) and the thought bubble on his open side;
* his pose and face (nervous, calm, happy pointing, shocked reaching, cheering);
* the colour set (purple, teal, wine, navy) and the light colour (yellow, cyan, magenta, orange);
* the camera: still, or starting close and settling back.
Same title = same picture (rebuilds are identical); a new day moves the setting and colours on. Off switch: ML_OPEN_VARY=0.
The render log prints `OPENING {...}` so each video's choice can be checked. Daily videos keep going through the
autopilot (approved when every check passes); only style tests wait for Naod.


## Posting order: new style first, old style is backup (owner 2026-12-15 11:51 AM CT)
* New-style videos always post first. Old-style videos are kept as a BACKUP and post only when no new-style video is
  waiting for that platform (publisher.py: is_creative, backup_old).
* Old-style posts already booked in Buffer come back out one for one as new-style videos wait (never one due within
  90 minutes). They return to the waiting line (publish/state*.json "backup"); nothing is deleted.
* MindLore build gate (story_gate.py) counts only new-style stock, so new-style Shorts keep being built even when many
  old-style videos wait.
* First run 2026-12-15 12:00 CT: ShelfMade 12 old posts taken back (the 12 approved new-style Shorts book after the
  daily limit resets at 6 PM CT); MindLore build of 3 new-style Shorts started.
