# How It Ticks 3D (real-looking Blender films)

Started 2026-12-14 at the owner's request: How It Ticks should look like the real world in 3D, with big objects first,
then the micro details.

## A topic is two files
- `scripts/ht3d/<topic>.json`: the narration, 8 beats `{"action", "say"}`, about 130 words, 40 to 60 s.
- `motion_modal/scenes/<topic>.py`: the Blender scene, its motion and its camera plan. Build it on
  `motion_modal/scenes/ht3d_common.py`, which holds the materials, primitives, timing helpers, camera planner and render loop.

## Make a film
Run the `ht3d-film` workflow with `topic=<topic>`. It does four things:
- voices the script (Kokoro af_heart, free);
- renders on 8 Modal L4 GPUs at once (the free credit, about $0.70 a film);
- adds the sound;
- publishes a release with the film, the clean film and the voice.

## Owner rules (built in)
- No subtitles and no title text. The motion must grab people in the first 1 to 2 seconds (`HT3D_CAPTIONS=1` brings
  captions back).
- Motion from frame 1, a big real object first, then the micro secret, and an ending that loops to the first shot.
- Check 8 to 10 key frames on the CPU before any GPU run: `FRAMES=1,70,... SAMPLES=8 SCALE=30 DEVICE=CPU python3.11 motion_modal/scenes/<topic>.py`
  (needs `pip install bpy==4.2.0` on Python 3.11).
- Known traps: `transform_apply` must never bake location or rotation (the shared `prim` already avoids it); set parent
  inverses only after `view_layer.update()`; spinning parts use the ZYX euler order; no camera path may pass through bodies
  or seats; a cutaway needs hollow parts (a solid cut face hides the inside).

## Films
| Topic | Length | Result |
|---|---|---|
| seatbelt | 44.8 s | 7/10. Owner: "very nice". In the review app (issue 132). |
| ballpoint_pen | 44.9 s | 7/10. In the review app (issue 133), no subtitles. |

## Owner rules (2026-12-14, after the throttle cartoon test)
- 3D only. No 2D or flat cartoon look ("style": "toon" is retired).
- No subtitles, top or bottom, and no word pop-ins. Only the 3 to 4 word title badge at the top.
- Next films: 40 to 60 seconds, more creative cameras and faster movement, new ideas never done before.

## Second 3D batch (2026-12-14 evening, owner yes at 4:13 PM CT)
New helpers in `ht3d_common.py`: `studio` (soft key, rim and fill on a seamless floor), `xray` (see-through shells),
`brushed`, `plastic`, `slow` (slow-motion window), `orbit` and `dolly` (moving cameras), `tube` (pipes, hoses, water that
fills along a curve), `place_between`, `shake`, `breathe`. Quick CPU check without the voice:
`python3 tools/ht3d_fake_timeline.py scripts/ht3d/<t>.json tl.json` (about 3.15 words a second, matches Kokoro).
Sound: part names decide the sound (tools/ht3d_parts_foley.py). Dog, books, toast, seat and gas specks ('pup', 'book',
'slice', 'seat', 'mist') are silent; 'gas' hisses; 'bub' gurgles. Avoid 'strip' (rip), 'chain' (rumble), 'dog' (ratchet).

| Topic | Length | GPU s | Cost | Result |
|---|---|---|---|---|
| toaster | 49.6 s | 3213 | $0.66 | In the review app (issue 145). |
| chair_lift | 52.7 s | 3340 | $0.69 | In the review app (issue 146). |
| toilet_siphon, dog_leash, egg_timer, disc_brake, power_window, deadbolt | | | | Scenes written and CPU-checked; renders failed: Modal workspace disabled at 22:37 UTC (spend limit). |
| gate_arm, cuckoo_clock | | | | Scripts only; scenes not written. |

Running total for batch 2: 6553 GPU s delivered ($1.35), plus GPU time lost in the runs that the spend limit stopped.

## Free CPU path on GitHub (2026-12-14, after Modal credit ran out)
- Workflow `ht3d-film-cpu.yml`: Kokoro voice, then N parallel CPU jobs (Blender 4.2.3, Cycles CPU, same samples 40,
  resolution and denoiser as the Modal L4 path), a motion pass for per-part sounds, then join + sound + title badge,
  released as `ht3d-<topic>-<run>` titled "(CPU)". Cost $0 (public repo).
- Look check (frames mode, run 49416342871): toaster frames 120, 600 and 1000 on CPU vs the Modal film differ by
  1.1 to 7.7 mean pixel levels out of 255 (denoiser noise only); same lighting and materials. Passed.
- Measured CPU time per frame at 40 samples on a 4-core runner: toaster ~92 s, cuckoo clock ~68 s, gate arm ~33 s.
  A ~1,200-frame film split over 8 jobs takes about 2 to 4 hours.
- Chaining: input `next` (comma list) starts the next topic when one finishes, so two chains of 8 jobs run at once
  and leave room in the free plan's 20 jobs for the daily runs. Started 23:33 UTC: egg_timer > toilet_siphon >
  dog_leash > disc_brake, and power_window > deadbolt > gate_arm > cuckoo_clock.
- Delivery: content-engine `ht3d-cpu-deliver.yml` (every 30 min) picks up each "(CPU)" release, checks length
  (>= 97% of the timeline, 40 to 62 s) and sound, copies it to gh-pages, adds the videos.json entry (topic_key
  ends in -3d) and opens a scene-review card with labels scene-review and checks-ok only. Queue and titles:
  content-engine data/scenes/ht3d-cpu-queue.json.
- 2026-12-15: run 49572980680 failed because one render job's apt-get install stalled for 10 minutes (exit 124),
  so the join and the rest of that chain never ran. The apt step now tries 3 times (update 3 min, install 4 min each).
  The failed job was re-run.

## YouTube posting limit (found 2026-12-15)
Buffer allows the How It Ticks YouTube channel only ONE post a day. Two YouTube slots a day made every second YouTube post
fail (the ballpoint pen on Dec 14 and 5 older ones). Fix in content-engine: one YouTube slot (12:30 CT) in posting-slots.json,
publish/youtube_one_a_day.py released the extra bookings, the publisher rebooked them one a day. The pen was reposted on
YouTube Dec 15 12:30 PM CT. TikTok and Instagram keep two a day. Two a day on YouTube would need the YouTube API key.

## YouTube moved to the YouTube API (2026-12-15 12:30 PM CT, owner yes)
* Key: YT_REFRESH_TOKEN_HOWITTICKS (shelfmade-dashboard secret, the How It Ticks Google account, checked: channel UCXjX-Qu_SeFJN-oV4C2JjSQ).
* tools/yt_ht.py + .github/workflows/ht-yt.yml (every 3 hours): approved How It Ticks videos get YouTube slots 12:30 and
  16:30 CT, 2 a day, up to 6 booked ahead, uploaded private with their publish time. Same order and title rules as
  content-engine ce_publisher.py (3D first, newest first), read from a checkout of content-engine. State:
  data/howitticks/yt-api-state.json. HT_NOW input uploads public right away.
* Buffer posts only TikTok and Instagram for How It Ticks now (content-engine posting-slots.json youtube = []); the 5
  YouTube posts that were booked in Buffer were taken back (publish/cancel_posts.py, state "moved_to_api").
* Pen (missed Dec 14) uploaded public Dec 15 12:20 PM CT: https://youtube.com/shorts/C2DyhzlqRS8

## Reference study 2026-12-15: "Drone propellers do NOT all spin the same way" (codebruh, 330K views, 96 s)
Owner asked: make the remaining How It Ticks videos the way this creator explains. Studied the full transcript and 12 frames.
- **Story = build it from zero.** Start with the dumbest version ("put four propellers on a board"), hit a problem, fix it, name the part: "But [problem]. So you [add part]. That's the [name]." A new problem every 6 to 8 s, so there is always a reason to keep watching.
- **Funny failures on screen.** "Surprise, you're a fidget spinner" (the body spins), "now it can't even get off the ground", "you're about to crash". The fail is shown, then fixed.
- **Second person, plain words.** "You put", "you grab the controller". No jargon until the part is named.
- **One set, one object growing.** Everything happens on one picnic table in one backyard; parts are added in place. Rare cutaways: a macro of the chip, a person holding the controller, an indoor floor.
- **Look:** toon/hand-drawn 3D with outlines and warm colors, not glossy realistic.
- **Captions:** one word at a time, big, centered low. (We currently run no captions.)
- **Title:** a surprising claim that contradicts what people think ("do NOT all spin the same way"), not "How X works".
- **Length 96 s**, fast cuts each line. Ends mid-sentence ("And that's how") so it loops into the first line.
- **Description:** short summary, 5 real sources, music credit (Kevin MacLeod, CC BY).
Gap vs our HT3D: we start from the finished object and x-ray it (problem, xray, secret...), 40 to 60 s, no captions, realistic materials, "How a X..." titles.
Proposed (waiting for owner yes): build-from-zero beat template with 2 fail gags, one set with the object assembling, word-by-word captions, toon outline look test, contrarian titles, 60 to 95 s, sources in the description. One test film first, then switch the queue.

## Build style template (2026-12-15, owner yes 20:30 CT; first test: vacuum_v2)
Storytelling copied from the codebruh study above. The LOOK stays ours: realistic, shiny studio 3D (coated plastic, brushed
metal, see-through shell). NO people, no hands (owner 20:32 CT: "Our look is realistic and shiny, keep this. And don't put a person.").
- Script (scripts/ht3d/<topic>.json): `"style": "build"`, NO `"captions"` key (owner 2026-12-16: no subtitles), a surprising `title`, `keywords` (part names).
  Beats follow the chain: need, then a part, then a problem ("But ..."), then the fix ("So you add ..."), then its name
  ("That's the ..."). A new problem every 6 to 8 s. Second person, plain words. Two funny failures shown on screen, then fixed.
  60 to 90 s. Ending (owner 2026-12-16: "that's how" was flat, make it more attractive): a short payoff that echoes the title's
  surprise, then a mid-sentence hook that runs straight into the first line. vacuum v3: "It never sucked. The air pushed. Which is
  why..." -> "If you want a clean floor, you need moving air." Keep the ending under the loop shot length (about 3 s). Description lists real sources.
- Voice (tools/ht3d_voice.py): a build script is voiced sentence by sentence (0.18 s gap) and each sentence's real
  start/end is stored in beat["sents"]; other topics are unchanged.
- Captions (tools/ht3d_words_mux.py, called by ht3d_mux.py for `"captions": "words"`): one big FredokaOne word at a time,
  centered at 72% height, timed by syllables inside each real sentence, part names yellow, title small at the top for 2.6 s.
  No sentence caption, no badge. NOT USED ANY MORE: owner review 2026-12-16 of the vacuum test: "we don't need subtitle".
  Build films carry no burned subtitles or text (the 2026-12-14 no-subtitles rule again applies to every style) unless Naod says otherwise.
  Mux at -16 LUFS stereo (vacuum v2 came out at -26 LUFS mono; v3 fixed with loudnorm).
- Scene: one set, the object assembles in place (parts pop in with a small overshoot when their name is said), the camera cuts
  to the part each beat talks about. Fails are shown with particles (names `mist_*`, `crumb*`: silent in foley).
  Name parts so foley fits: spinning `rotor`/`wheel` whir; hoses `shroud_*` (not `pipe`, which sounds like water).
- Delivery: add the film to content-engine data/scenes/ht3d-cpu-queue.json. A `"style_test"` entry may be 40 to 92 s and gets
  videos.json `"no_post": true` plus the `style-test` label: approving it files it under Saved but no publisher posts it
  (ce_publisher never_post, tools/yt_ht.py) and the autopilot never decides it.
- To make every remaining film this way: give each queued topic a build script (style build, no captions, 60 to 90 s,
  two fails), rebuild its scene as an assembly on one set, and widen the deliver length check to 40 to 92 s for all films
  (drop `no_post` once the owner approves the style).

## Vacuum style test v3 (2026-12-16 04:20 CT)
Owner review of v2 (card #158): "it is good... we don't need subtitle... the ending... can be more attractive... everything
else is perfect." v3 = same v2 picture (film.mp4 of ht3d-vacuum_v2-49704469040, caption-free), last line re-voiced with the same
Kokoro af_heart voice ("It never sucked. The air pushed. Which is why", 3.0 s, fits the loop shot, ends on a clean rug that loops
into the opening crumbs), part foley from motion.json, plain mux without text, loudnorm -16 LUFS stereo. No re-render. Card #159,
tag ce-20261216-0420-vacuumv3 (no_post). #158 closed as superseded.

## Title rule: curiosity titles (2026-12-15 21:21 CT, owner: "rename all everything like that")
Our best titles name the hidden part or the surprise: "Why the Orange Carrier Turns Slower" (1,322 views), "Why a Tiny Ball
Locks Your Seatbelt" (1,186), "How a Tiny Ball Makes Your Pen Write" (1,087). Weakest: "How a Retractable Dog Leash Works" (309 in 5 h).
- Still How/Why, 4-8 words, one ⚙️ at the end, under ~60 characters (ce_publisher.title_ok).
- Never "How a X Works". Name the hidden part (spring, gas, scissors, siphon) or the surprise (needs no battery, never sees your car).
- Every claim must be true and shown in the film's beats. ce_publisher.title_plain() prints a NOTE for the old form.

| Film | Old title | New title |
|---|---|---|
| dog_leash (YT axN4I2PmMiU, public) | How a Retractable Dog Leash Works | How a Snail-Shell Spring Reels In Your Leash |
| gate_arm (YT 22L1u21owS4, Dec 16) | How a Parking Gate Knows You Are There | Why a Parking Gate Never Sees Your Car |
| deadbolt (YT iAybas2ccIc, Dec 16) | How a Deadbolt Really Locks Your Door | Why You Can't Push a Deadbolt Back In |
| power_window (YT dNLJivBEJBA, Dec 17) | How a Car Window Goes Up | How Hidden Scissors Lift Your Car Window |
| chair_lift (YT 9jMnQwqKhko, Dec 17) | How Your Office Chair Lifts You | How Trapped Gas Lifts Your Office Chair |
| toaster (YT D-TdPTAznWk, Dec 18) | How a Toaster Knows When to Pop | How a Bending Metal Strip Pops Your Toast |
| egg_timer (queue) | How a Kitchen Timer Counts Down | Why a Kitchen Timer Needs No Battery |
| toilet_siphon (queue) | How a Toilet Flush Pulls It All Away | Why Your Toilet Flush Is Secretly a Siphon |
| disc_brake (queue) | How a Bike Disc Brake Stops You | How One Finger Stops a Speeding Bike |
| cuckoo_clock (queue) | How a Cuckoo Clock Makes Its Bird Sing | How Two Tiny Bellows Make a Cuckoo Sing |
| umbrella ce-20261212-0253 | How One Push Opens Umbrella | How One Push Opens an Umbrella (grammar) |

Where: content-engine videos.json, review index, ht3d-cpu-queue.json; Buffer TikTok/Instagram posts via content-engine
workflow ce-retitle-posts. YouTube: tools/yt_retitle.py + workflow ht-yt-retitle (hourly, no-op when titles match). It needs the
How It Ticks key with edit rights: tools/howitticks_youtube_key.py now asks for the full `youtube` scope; the old key could only upload.
