# Doodles motion (2026-12-12)

## Owner ask
Doodles feel boring: Leo and Mia only sit and talk. Keep them exactly as they look, but make them move.

## Why not a cut-out rig
Each video uses one AI painting of Leo and Mia. Nothing is hidden behind them (legs under the desk, the back of an arm), so cut-out parts can only lean and sway. That is close to the current head and shoulder motion.

## What works: free image-to-video from their own picture
- Model: Wan 2.2 image-to-video on a free Hugging Face ZeroGPU Space (`zerogpu-aoti/wan2-2-fp8da-aoti-faster`), the same path How It Ticks uses (`content-engine/scene_lib/hf_motion.py`, new `raw=True` option for character prompts).
- Test: `content-engine/doodles_motion_test/` and workflow `doodles-motion-hf`. Two 4-second clips from the approved reference picture, about 1 minute each.
- Result: same faces and clothes, real body movement (jump, wave, clap, lean, head tap). Some motion blur on fast arms. An excited face can open the mouth.

## Kaggle slot problem found on the way
- Kaggle allows 2 GPU sessions at once and a queued notebook counts.
- `doodles-make` sat queued for 5 hours after a run gave up, blocking every later run. New `doodles_engine/kaggle_free.py` replaces a stuck queued notebook with a CPU no-op. `kaggle_make.py` now calls it when it gives up waiting.
- After that, Kaggle still reported 2 sessions in use with nothing visible (likely older queued versions). The CLI cannot cancel sessions by id. Read-only workflow `kaggle-status` shows the notebooks.
- Kaggle motion test (`motion_test/`, workflow `doodles-motion-test`) stays as a backup path.

## Next (after owner approves the look)
1. One moving clip per shot, prompted from the shot's existing action line (the story writer already writes one physical action per shot).
2. Mouths closed in the clip prompt; existing lip sync on top.
3. Face check per clip; a bad clip falls back to the still shot.
4. Watch the free Hugging Face daily GPU time (a few minutes a day); Kaggle as the second source.

## Update 12:10 CT: full one-minute test failed review
- Owner review: the 3 moving shots were "ugly and messed up", noses off the face. The two silent clips were "perfect".
- Cause: our own mouth drawing (fastlip) re-found the face on every moving frame. On fast, blurry frames it found the face in the wrong place and bent the cheek and nose. The video model was not the cause.
- Also: the free Hugging Face ZeroGPU quota gave only 3 clips (about 5 GPU minutes a day). Owner needs 3 to 4 videos a day, about 30 to 40 moving shots.
- Rule from now on: no hand-drawn mouths on moving video.

## New direction: one model that moves AND talks
- InfiniteTalk / MultiTalk (MeiGen, Apache-2.0, Wan 2.1 I2V 14B base): image + each character's voice -> video with lip sync, face, head and body movement together. Supports two speakers in one picture and cartoon characters. The prompt still steers the action.
- Speed: lightx2v LoRA cuts 40 steps to 4. Low-VRAM mode (`--num_persistent_param_in_dit 0`) and int8/FP8 weights make it fit a 16 GB GPU.
- Compute, free only: Kaggle about 30 GPU hours a week (P100 or 2x T4, 12 h sessions). Backup free sources if Kaggle is too slow: Modal Starter credit ($30 a month, resets), Lightning AI free credits. Both need an owner account.
- Plan: (1) test one 10-second Leo and Mia scene on Kaggle and measure minutes and face quality; (2) if good, make it the Doodles video stage; (3) keep the face check; (4) add a second free GPU source only if the daily volume does not fit.
- Blocker: Kaggle still reports 2 GPU sessions in use with none visible (since about 15:14Z).

## InfiniteTalk on Modal: first clip (14:05 CT)
- Modal needs a card on file for any GPU (T4, L4, L40S all refused without one). Owner added a card and set the spend limit to $0, so only the $30 monthly credit is used.
- Code: `motion_modal/app.py` (Modal app, weights in volume `infinitetalk-weights`), `motion_modal/voices.py` (Qwen3-TTS tracks, CPU), workflow `doodles-infinitetalk`.
- Setup fixes: Python 3.11 image, torch 2.4.1 installed last (nccl), diffusers 0.33.1, inspect.ArgSpec import removed, CUDA devel image so the fp8 Marlin kernels compile (cached in the volume).
- Result: 12.9 s, 448x832, 25 fps, voices included. Faces stay clean in every checked frame; mouths match each speaker; heads turn and hands gesture. Movement is moderate (no big jumps yet).
- First GPU job: 1721 s on L40S, including the one-time kernel compile and model load. A second run measures the real per-clip time.

## Production: the TALK engine (owner 2026-12-12 15:20 CT)
Owner: "implement with the system... not just a podcast... funny things that go with the movement". Every Modal clip is now a real video that goes to the review app, then YouTube on approval. No more test-only spend.
- `doodles_engine/talk_make.py`: after Kaggle makes the voices and the picture, it builds Leo's and Mia's voice tracks on the same timeline as the old render, finds each face, sends picture + tracks + the shots' actions to InfiniteTalk on Modal, runs the mouth match check, then adds the real sounds and writes `short.mp4`. On any failure, `gh_doodles.py` falls back to the old render.
- Mouth match check (`motion_modal/check_sync.py`): Leo's mouth must follow Leo's voice and Mia's must follow Mia's. If they are swapped, the clip is made once more with the faces swapped; if it still fails, the video is not made with this engine.
- Face boxes are `[top, left, bottom, right]`. The first clip used the wrong order and swapped the voices.
- Stories: not a podcast any more. One real everyday place per video (new field `place`), a big visible body action in every shot. Old podcast stories are skipped while TALK is on (`DOODLES_TALK=0` brings them back).
- Picture: Leo left, Mia right, standing, knees up, room to move, no desk, no microphones.
- Budget: `DOODLES_TALK_PER_DAY` (default 1 until the speed fix) so the free $30 lasts the month; the Modal spend limit is $0, so a used-up credit stops the engine and the old render takes over.

## Failure and guards (2026-12-12 evening)
- First daily TALK run: the Modal job timed out after 1 hour (about $2). Cause: InfiniteTalk's default `offload_model=True` moved the 14B model between GPU and CPU on every step. Fix: `--offload_model False` (L40S holds it).
- Guards so it cannot happen again (`talk_make.py`):
  1. Spend ledger `data/doodles/talk-spend.json`: every Modal GPU second is recorded by month (L40S $0.000553/s, modal.com/pricing).
  2. Monthly cap `DOODLES_TALK_MONTH_USD` (default $25): if the next video would pass it, the old render is used, so the free $30 is never exceeded.
  3. Per-video limit `DOODLES_TALK_MAX_GPU_MIN` (default 25 min). The Modal job's own timeout is set from the measured speed, so a slow run is stopped by Modal itself.
  4. Video length limit `DOODLES_TALK_MAX_SECONDS` (default 40 s).
  5. Speed is learned from the last good runs; until one is measured, the job gets at most 25 GPU minutes.
- Tests: `tests/test_talk_guards.py`.

## SPLIT engine (2026-12-12 night) and fixes (2026-12-13)
- TALK (move + talk in one model) measured: model load 40 s, then about 5 minutes of GPU for every 3 seconds of video (4 steps x 71 s). A 37 s video needs about 75 min (~$2.50). Turned off (`DOODLES_TALK=0`).
- SPLIT (`action_make.py`, `motion_modal/action.py`): Wan2.2-TI2V-5B makes moving clips for shots 1, 3 and 5 (mouths closed, voices over); the other shots keep the old lip-synced close-ups. First run: 3 clips in 405 GPU seconds, $0.24.
- Fix: the eye check was built for still pictures and held the first SPLIT video for "eyes changing" in the moving shots. It now skips moving shots; each moving clip must keep both faces in most frames instead, or that shot stays still.
- Fix: action stories had 12 short turns and 67 words; the voices took 44 s and the story was held for length. Action stories (they name a `place`) now use 50 to 60 words in at most 10 turns.
- Fix: Kaggle's free GPU queue often passes 45 min at night; the wait limit is now 90 min (`DOODLES_QUEUE_LIMIT_MIN`).
- Modal spend so far in December: $6.44 of the $30 free credit (guards cap it at $25).
- 2026-12-13: the Kaggle lip-sync GPU sat queued for 1.5 to 3 hours on several runs. After 20 min queued (`DOODLES_LS_QUEUE_MIN`), the queued notebook is released and the talking shots use the built-in mouth sync on still frames, which is safe on stills.

## Owner review of the first SPLIT video (2026-12-13 14:16 CT): rejected
- Headphones and mic stands in a hallway (fixed earlier the same day: action picture has no podcast props).
- "The movement was just short", and "the lip at some point wasn't syncing": voices played over moving shots whose mouths were closed.
- Owner: movement must be normal and human-like, not fast; mouths and eyes must always match.

### Change: ACTION BEAT
- A moving shot now starts with a silent action beat: the clip plays at its own real speed (up to 3 s) while nobody talks. Then that shot's lines start on the lip-synced picture. Every mouth on screen matches the sound.
- Action prompt asks for natural, calm, human-like movement at real-life speed (fast, jerky and exaggerated motion are in the negative prompt).
- Action stories: 35 to 45 words in at most 8 turns, so dialogue plus up to three 3 s beats fits 40 s. `action_make.py` only adds as many beats as still fit.
- 4:15 PM retry: Kaggle ran, but both stories were held before lip-sync at 19 to 21 s of talk: the talk check still wanted
  22 to 40 s. It now allows talk 9 s shorter for action stories (three 3 s action beats come later), only when the action
  clips will be made (DOODLES_SPLIT on and Modal set). Test: tests/test_doodles_pacing.py ActionBeatPacing.

## Owner review of the evening videos (Dec 13, 8:30 PM CT) and fixes (approved)
Found by frame review: Leo's gray hoodie turned yellow in a moving shot (the action prompt named "yellow hoodie" and "green
sweater", so the video model repainted the clothes); a face smeared; dark purple smudges round the mouths (the fast built-in
mouth sync, used when the Kaggle lip-sync GPU stayed queued); one video opened on a still picture (its first clip was dropped).
- Prompt names no clothes: "the same boy and girl exactly as in the picture". Clothing changes are in the negative prompt.
- CHARACTER_CHECK (`action_make.same_characters`): top colour below each face must stay within 18 (Lab a,b) of the story
  picture. Measured: the yellow-hoodie clip 21.6 (dropped), a good clip 9.1 (kept).
- FIRST_SHOT: if shot 1's clip is dropped it is made once more; if it still fails the video is held (never a still opening).
- No fast mouths: if the cloud lip-sync does not finish, the video is held (DOODLES_ALLOW_FASTLIP=1 brings the old fallback
  back). The lip-sync queue wait is now 45 min.
- Longer and more physical (owner): 40-60 s videos, 45-58 words in at most 10 turns, every one of the six shots moves (about
  $0.30 of Modal credit a video), and the writer must give every shot a different physical action, not two people standing
  face to face.
- 9:58 PM follow-up (owner rule: fix failures without waiting): "One bad review" also showed a blurred Leo, a garbled
  line ("My told you so scoreboard just hit sixty-six") and a story about an unseen "Dave".
  - BLUR_CHECK in `action_make.same_characters`: face detail must stay at least 0.2 of the story picture's. Measured:
    blurred clips 0.04-0.12 (dropped), a good clip 0.31 (kept).
  - Writer: only Leo and Mia exist in the story; a line naming anyone else is rejected. The dialogue judge marks any garbled
    line as not natural, so it never passes.
