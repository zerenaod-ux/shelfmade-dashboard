# All systems: where they were and what improved (updated 2026-12-15 12:00 PM CT)

One page per system: where it started this month, what changed, and where it is today.
The details and dates are in docs/OWNER-WORK-LOG.md and each system's own doc (listed under each system).

## ShelfMade
- **Before:** plain whiteboard Shorts that opened on a title card. Naod approved every video himself.
- **Improved:**
  - Hook opening (Dec 14): frame 1 is already the first picture being drawn, so there's no title card.
  - CREATIVE style (Dec 14), with living pictures (bounce, wobble, pulse, swing), paint splats and morph transitions.
    - 13 test rounds fixed the see-through double picture and the room tags that got cut inside a word.
  - Naod approved the creative style (Dec 14). It is now ON for every daily Short. Long videos are unchanged.
- **Now:** fully automatic. The system reviews, approves and posts by itself. Naod considers ShelfMade done.
- **Dec 15:** new style always posts first; old-style videos are a backup (post only when no new-style video waits).
- **Docs:** SHELFMADE-WHITEBOARD-TESTS.md

## MindLore
- **Before:** narrated Shorts that Naod found boring.
- **Improved:**
  - CREATIVE style (Dec 14): Mo, a doodle character in neon, acts out the story.
    - Live drawings, camera moves, flip, whip and dive transitions. No subtitles.
    - Versions v3 and v3.2 added a richer Mo, mouth movement only when Mo roars, and a topic object carried through every scene.
  - Naod rated it 10/10 (Dec 14). The daily Shorts switched to it.
  - Varied openings (Dec 14): every video's first picture is different, so the channel isn't flagged as repetitive.
    - 5 settings, 3 positions, 5 poses, 4 colour sets and 2 camera starts.
- **Now:** fully automatic, with auto-review.
- **Dec 15:** new style always posts first; old-style videos are a backup. The build check counts only new-style videos, so new ones keep being made.
- **Docs:** MINDLORE-CREATIVE-2026-12.md

## Doodles (Animation Doodles)
- **Before:** Leo and Mia sat and talked like a podcast. Naod found it boring and blamed it for low views.
- **Tried:**
  - AI movement video on Kaggle and Modal: messy motion, and it cost money. Stopped Dec 14.
  - Cut-out (puppet) tests v1 to v5 (Dec 14 to 15), with real poses, real blinks, walking and per-pose talking mouths.
  - Naod's verdict on v5 (Dec 15): the mouths look fake, the chin moves, mouth sizes jump, movement gets stuck, and the sound is ugly. Rejected.
- **New direction (Dec 15, in progress): "storybook" style.**
  - Nobody talks on screen, so there is no mouth trick to fail.
  - A warm narrator (Kokoro, free) tells a short, funny story while Leo and Mia act it out with real expressions. Every shot is a real Doodles-look still (free Kaggle stills only).
  - Movement is small and always on: a slow camera glide, breathing, and clean cuts on the words.
  - Sound is the narrator and soft music only. There are no synth sound effects.
  - First story: "The last cookie" (a cafe, one cookie, Leo's fake "look, a puppy!" plan, Mia shares but not equally).
  - Code is in doodles_engine/storybook/make.py.
- **Now:** daily Doodles stays OFF until Naod approves the new style. Already-approved videos may still post.
- **Docs:** DOODLES-CUTOUT-2026-12.md (all the tests)

## How It Ticks
- **Before:** 2D explainer videos that Naod found too short and narrow.
- **Improved:**
  - 3D Blender films (Dec 14), 40 to 60 s each. There are no subtitles; each film has only a short 3 to 4 word title badge on top.
  - Each moving part makes its own sound, taken from its real motion.
  - 3D posts first. 2D posts only when no 3D video is waiting.
  - After Modal's free credit ran out, the films render for free on GitHub's computers ($0).
  - Approve fix for cards with a topic suffix (Dec 14).
- **Now:**
  - About 14 posts are scheduled.
  - Toaster and chair are approved.
  - Power window is in the review app. Deadbolt is being delivered.
  - Toilet siphon, dog leash and disc brake are rendering.
  - Egg timer needs a re-render. Gate arm and cuckoo clock are next.
- **Docs:** HT3D.md

## Geary Town (new kids channel, @GearyTown)
- **Before:** none. The plan was written Dec 14 (KIDS-CHANNEL-PLAN.md).
- **Built (Dec 14 to 15):**
  - Channel setup:
    - Set to made for kids.
    - Banner, profile picture and watermark made in Blender.
    - Description done.
  - A 3D toy-town pipeline: writer with an originality check, Kokoro voices, music and sounds, Shorts cutter.
  - Renders on its own Modal account (spend limit $0, usage limit $30). ep001 cost $5.55 in total.
  - Shorts are a real tall crop.
  - Studio app card added.
- **Posting rule (Dec 15, same as the other channels):**
  - Full episodes go straight to YouTube by the YouTube API (kids-yt.yml): made for kids, Mon/Wed/Fri at 7:30 AM CT. This waits on the one-time Geary Town YouTube key (secret YT_REFRESH_TOKEN_GEARY).
  - Shorts go through Buffer, one a day at 4 PM.
- **Now:**
  - ep001 posted at 6:45 AM today.
  - Short 1 is booked Wed 4 PM and Short 2 Thu 4 PM.
- **Docs:** KIDS-CHANNEL-PLAN.md, KIDS-PIPELINE.md

## Scanner V2
- **Before:** alarms only. Phone rings stopped mid-morning, and heads-ups vanished after 10 minutes.
- **Improved (Dec 13 to 15):**
  - Lead-time log: each stock's first heat-up and the 35 minutes before each alarm.
  - OPEN RUN heads-up for the first 30 minutes after 4:00 AM ET.
  - Every heads-up of the day is kept.
  - Phone rings fixed: the free ntfy quota had run out. Now there is a daily budget, and rings go first.
  - Every alarm and heads-up for $0.01 to $5 rings.
  - Studio app:
    - Two clear steps: "Heads-up, get ready" and "Alarm, move confirmed".
    - Chart buttons.
    - Alarm times in CT.
    - Pull to refresh.
    - Full day review: winners, failures and neither.
  - Evening learning: after each close it grades every alarm and heads-up and tests about 25 rules. Proven rules go to Naod for a yes.
- **Now:**
  - Learning day 3 (Dec 15).
  - The pattern so far: premarket spikes mostly fail. The 8:32 to about 9:10 AM CT climbs were Monday's and Friday's winners.
- **Docs:** scanner-v2 docs/LEARNING.md, ALARM_TIMING, CHANGELOG.md

## Studio app (all systems)
- The same Home card and Status card for every channel: views, today's gain, subscribers, scheduled and waiting.
- The channel switch covers All, ShelfMade, MindLore, Doodles, How It Ticks and Geary Town.
- The app has a scanner tab and a review app for every video.

## Dec 15 afternoon updates (where to look)
- **Doodles:** The Last Cookie missed noon. YouTube hit Buffer's 1 a day limit, so it went up through the YouTube API (tools/yt_short_now.py, workflow yt-short-now). Instagram rejected mono sound; storybook videos are stereo with faststart now. The publisher can re-post a failed post at a set time (field due_at). Read-only Buffer check: workflow buffer-post-status.
- **Geary Town:** Modal cost bug fixed (the CPU rendered beside the GPU and was billed about $9). GPU only now, 2x faster. ep002 fixed and approved (posts Thu 7:30 AM). ep003 "Bea's Shape Stops" built from new viral research (KIDS-CHANNEL-PLAN.md section 19); final shot fixes in progress. Tools: kids-splice (two spans, Shorts re-cut), kids-release-from-pages. No unverified third-party downloads in render jobs.
- **Scanner V2:** UI only. Heads-ups split into "became alarm" and "heads-up only" on phone and desktop; desktop history shows the alarms that rang with Held gains / +10% then fell / Losers / Neither. Tracking plan Dec 15 to 17 in scanner-v2 docs/LEARNING.md; rules come to the owner one at a time for a yes.
- **Eritrean Doodles:** Tigrinya voice hunt (ERITREAN-DOODLES-PLAN-2026-12.md): Gemini Kore and Puck sound best but cost money; MMS is free but not allowed on a monetized channel; the owner prefers his own voice or free paths. First test: a TikTok comedy clip turned into animals with the original voice (private test only, creator credited). Process written there as "Clip to animals: how it works".
- **Rule:** every change gets a line in OWNER-WORK-LOG.md and an update in the system's own doc. This file is the map.

## Repo split plan (owner approved 2026-12-15, 3:33 PM CT)
Name: the Eritrean channel is **Eri-Doodles** everywhere (owner, 3:35 PM CT).
Geary Town and Eritrean Doodles each get their own repository and full pipeline, connected to the one Studio review app.
1. Owner creates empty private repos zerenaod-ux/geary-town and zerenaod-ux/Eri-Doodles (GitHub only lets him create repos).
2. Move code, workflows, docs and data: Geary = kids_engine/, kids-film-gpu, kids-splice, kids-yt, kids-release-from-pages (shelfmade-dashboard) + kids_deliver, kids_publisher, kids queue/publish data (content-engine). Eritrean Doodles = data/eritrean-doodles/, from_clip.py, clip-fetch, ed-clip, voice tools, ERITREAN-DOODLES-PLAN.
3. Secrets set in the new repos (Modal kids key, Geary YouTube key, Gemini, Buffer if used) with the owner, one at a time.
4. Review app keeps a tab per channel; review cards for each channel open in its own repo.
5. One full test run per channel (render, review card, approve, post) before the old copies are switched off. Old copies stay until the new run passes.
6. Each repo gets README (what it is, how it runs, costs), docs/PIPELINE.md, docs/WORK-LOG.md, following the same layout as the existing systems.

### Repo split: phase 1 done (2026-12-15, ~3:50 PM CT)
- **zerenaod-ux/geary-town** (commit d143a49): kids_engine/ (all code, ep001 to ep003 scripts and scenes, state files), motion_modal/scenes/ht3d_common.py, Fredoka font, tests, workflows kids-film-gpu, kids-film-cpu, kids-splice, kids-release-from-pages, kids-yt (all manual only, the kids-yt timer is commented out), review_and_posting/ (kids_deliver.py, kids_publisher.py, their workflows and data from content-engine, as reference), README, docs/PIPELINE.md, RESEARCH.md, SECRETS.md, WORK-LOG.md. Absolute /home/claude paths in compose_banner.py and stills.py made relative.
- **zerenaod-ux/Eri-Doodles** (commit a849bc9): data/eritrean-doodles/ (clip, test 1 and test 2 films, ed1 stills, voice tests), doodles_engine/puppet/ (puppet.py, ed2.py), storybook from_clip.py + make.py, kids_engine/sound.py (music), cutout stills kernel + ed1 jobs and key frames, eritrean_test/ (Dec 11), tools (clip beats, voice hunt and check), workflows clip-fetch, ed-clip, tigrinya-voice-hunt, doodles-stills, eritrean-test (manual only), README, docs/PLAN.md, SECRETS.md, WORK-LOG.md.
- **Still live in the old places:** everything. Geary renders, review cards and posting keep running from shelfmade-dashboard and content-engine until phase 2 (ep002 Thu 7:30 AM is safe). ep004 and later Geary work done in shelfmade-dashboard must be copied over again before the switch.
- **Phase 2 (checklists in each README):** Naod adds secrets (Geary: MODAL_KIDS_TOKEN_ID, MODAL_KIDS_TOKEN_SECRET, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN_GEARY, GEARY_BUFFER_TOKEN; Eri-Doodles: KAGGLE_API_TOKEN, optional GEMINI_API_KEY), Studio app tabs, one full test run per repo, then turn off the old copies the same day.
