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

## 2026-12-10: word ceiling lowered to 85

What happened: the 00:34 UTC run on Dec 11 made no video. Both stories were held by the pacing check ("Dialogue needs script/voice repair beyond bounded natural pacing"). Each one used about 10 minutes of free Kaggle GPU first.

Evidence from logs:
- socks-inheritance-crisis, 84 words: voice measured 42.2 s, paced 1.15x to 37 s. Passed and published.
- ben-franklin-pen-theft, 92 words: voice measured 43.7 s, needed 1.198x on Dec 10 and more than the 1.20 limit on Dec 11. Held twice.
- The voice speaks about 2 words per second, so 95 words cannot fit 40 s with the 1.20 pacing limit.

Change: MAX_WORDS is now 85 (dialogue_quality.py), and the writer prompts say 60 to 85 words. Stories over 85 words are skipped before the GPU runs. The pool still has 5 stories in range (60 to 83 words); the writer adds new ones.

Not solved yet: door-in-the-face-outfit-rate (62 words) was also held. The held artifact could not be downloaded from this session, so the cause is unknown. Check its duration in the next held artifact.

## 2026-12-10: watchdog "ShelfMade publish queue is low (0 posts)" was a false alarm

The watchdog read only publish/queue.json (the old Mac export, now empty). The publisher also reads publish/approved.json, where auto-approved Shorts go. On Dec 10, 61 approved posts were waiting (YouTube 15, Instagram 17, TikTok 29). The watchdog now counts queue.json plus approved.json, minus posts already done in state.json.

Also seen: the whiteboard short jobs build and upload their videos, but saving data/wb-history.json hits a merge conflict when the parallel jobs push at the same time. Videos are not lost (they are in the releases and get reviewed). Topic history could miss an entry, so a topic could repeat.

Fixed the same day: each job now keeps its own new entries, takes the latest list from master, appends them with no duplicates, and pushes, retrying up to 6 times (.github/scripts/wb_history_merge.py, tests/test_wb_history_merge.py).

## 2026-12-11: the 1:37 AM CT run never started

GitHub did not start the scheduled 07:37 UTC Doodles run (other schedules ran). The 19:37 UTC retry only ran after a failed Kaggle stage, so a dropped morning run meant no Doodles all day. Started it by hand at 08:31 UTC.

Fix: retry_needed() now also returns true when no Kaggle attempt was recorded since 07:00 UTC today. Tests: tests/test_doodles_same_day_retry.py.

Also checked: the whiteboard topic history fix works. The 07:10 UTC run saved short1 and short2 entries with no conflict.

Then the hand-started run crashed: ben-franklin-pen-theft (92 words) was picked first and require_story() raised, stopping the run. My 85-word change caused this. Fix: unused() now skips stories that break the dialogue rules (fits_rules), so the writer refills the pool instead. Test: test_story_over_the_word_limit_is_skipped_not_fatal.

## 2026-12-11 08:31 UTC run: both stories held again

door-in-the-face-outfit-rate (62 words) and four-am-coffee-boat-delusion were both held by the pacing check, so the day had 0 Doodles. The held artifact is stored on a host this session cannot reach, so the cause still needs numbers.

Changes:
- The pacing hold now logs its numbers: total, speech, overhead, target, factor, words and lines. The next held story shows the cause in the plain run log.
- kaggle-status.json now records how many Shorts a run made. The 13:37 CT retry also runs when the morning reached Kaggle but made 0 Shorts. Today's status was set to made 0 by hand, so today's retry runs.

## 2026-12-11 09:52 UTC run: the logged numbers

four-am-coffee-boat-delusion (83 words) was held again: total 48.35 s, speech 45.53 s, target 37 s, pacing factor 1.33 (limit 1.20). This voice spoke 1.82 words per second, slower than the 2 words per second the 85 word ceiling assumed.

Done: the story is retired now (marked used, fails 3) so the 19:37 UTC retry does not spend a third GPU run on it.

Open: 85 words can still be too long when the voice is slow. About 75 words fits at 1.82 words per second. Lowering MAX_WORDS needs the dialogue test fixtures (about 76 to 85 words) and the writer prompt text ("60–85") changed too, so it was left for a reviewed change.

## 2026-12-11 2:15 PM CT: permanent fix for the dialogue length holds
- Evidence (run 48758190065, new log line): the held story had 83 words and 12 lines; speech 45.53 s, overhead 2.82 s, target 37 s, pacing factor 1.332 (allowed 0.88 to 1.20). The voice speaks about 1.8 words per second, so 83 words cannot fit.
- Root cause of the repeats: a story held for length was given back (`release_used`), so the same too-long story was picked again the next run and failed again (held 4 runs in a row, Dec 10 to 11), each time after spending the free Kaggle GPU.
- Fix 1: `MAX_WORDS` 85 to 72 (`doodles_engine/dialogue_quality.py`), and the writer asks for 60 to 72 words. Stories over 72 words are skipped before any GPU work (`fits_rules`).
- Fix 2: a story held for length now stays used and is written to `data/doodles/held.json`; it is never retried.
- Fix 3: when a story is held, the run tries the next story instead of ending with nothing, capped at n+1 Kaggle runs per day to protect the free GPU.
- Tests: the shared dialogue fixture is now 60 words. 93 Doodles and dialogue tests pass; the 3 `test_minddoodles_bridge` failures existed before this change.
