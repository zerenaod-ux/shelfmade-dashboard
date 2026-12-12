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
