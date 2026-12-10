# Doodles reliability — December 9, 2026

## What changed

- **Eye check v2** (`doodles_engine/eye_audit.py`, policy `doodles-eye-stability-v2`): the face is tracked per shot
  (detection every 0.4 s, running median of 5, smooth crops). Limits: open 14.0 (was 9); a "bad bridge" must last
  3 frames in a row. Both Shorts held earlier now pass; 12 eye tests pass.
- **Held Shorts are kept for diagnosis:** `doodles.yml` uploads the held video and eye report, and
  `doodles-diagnostics.yml` copies a held artifact to the `doodles-diagnostics` branch with still frames.
- **State is always saved** (`doodles_engine/git_heal.py`): run 48305157164 could not save because a
  `git pull --rebase --autostash` conflicted on state files the remote had changed, leaving the repo "unmerged".
  `git_heal` keeps this run's version of conflicted files and drops the leftover stash. It runs after every pull in
  `_state_push` and before the final save step. Test: `tests/test_doodles_git_heal.py`.

## What still fails, and why

- **Kaggle GPU queue.** On Dec 9 the GPU job waited in the queue for 3 hours and timed out. Outage mode gave the story
  back so nothing was wasted. This is free GPU capacity, not a code fault.

## Growth: problem and plan

See [vidiq/doodles-2026-12-09.md](vidiq/doodles-2026-12-09.md): viewers swipe away in the first 10 to 15 seconds and nobody shares; the fix is 25 to 35 second Shorts that open on an everyday feeling.

## Plan

1. Watch the next daily run: it should save its state even if the pull conflicts.
2. Done (Dec 9 evening): the GPU job gives up after 45 minutes in the Kaggle queue (`DOODLES_QUEUE_LIMIT_MIN`), and
   a 1:37 PM Chicago run retries the same day, but only when the morning Kaggle stage failed (`retry_needed`).
3. Connect the Doodles channel to vidIQ (on hold by the owner) to see what viewers share.
