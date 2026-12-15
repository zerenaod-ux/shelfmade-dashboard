# Geary Town kids pipeline (draft)

Built Dec 15, 2026 from docs/KIDS-CHANNEL-PLAN.md. This is its own pipeline. Nothing posts until Naod creates the channel
and connects Buffer. Cost: $0 (free GitHub CPU runners, free Kokoro voices, music and sounds made by code).

## The parts

| Step | File | What it does |
|---|---|---|
| Show bible | kids_engine/bible.json | Cast, voices, colors, places, lesson types, script rules (8 words a sentence, lesson said 3 times, 2 to 3 questions, 3 to 4 minutes, banned scary words). |
| Episode writer | kids_engine/writer.py | `check` tests a script against the rules and against the last 30 episodes (no same problem, at most 2 of problem, place, helpers, lesson the same, under 35% same lines). `new --type count --lesson five` drafts one with the shared free writer (llm.py) and retries until it passes. |
| Voices | kids_engine/voice.py | Each character has its own Kokoro voice. Writes voice.wav and timeline.json (beat times, a mouth curve per beat, question pauses of 2 s for kids to answer). |
| 3D scene | kids_engine/scenes/geary_common.py, ep001.py | Toy town, Geary and Bea, built on the How It Ticks Blender toolkit. Every value is a function of time, so any frame range renders alone. Big lesson numbers are 3D objects, not subtitles. |
| Sound | kids_engine/sound.py | Ukulele and bell music loop (ducked under voices, lifted for the party), sound effects from each beat's `sfx` list, wheel whir and engine hum foley. |
| Mux | kids_engine/mux.py | Film (rendered on twos at 1280x720) upscaled to 1920x1080, mixed sound, -16 LUFS. |
| Shorts | kids_engine/shorts.py | Two vertical 1080x1920 Shorts cut from the episode (beat windows in the script), no extra rendering. |
| Weekly compilation | kids_engine/compile.py | Joins episodes and writes YouTube chapter lines. |
| Checks | kids_engine/check.py | Length, size, black or white frames, loudness, peak, sound start. |
| Review | kids_engine/review.py | Puts an episode in the existing review app, marked Kids. How It Ticks publishing skips kids videos; the autopilot never approves them. |
| Publish gate | kids_engine/publish.py, status.json | OFF. Needs "publishing": "on" and a Buffer channel id. |
| Workflow | .github/workflows/kids-film-cpu.yml | Script check, voices, 8 frame ranges with at most 2 to 4 runners at a time (low priority), join, Shorts, checks, a review-only prerelease. |

## Run an episode

1. Add `kids_engine/episodes/epNNN.json` (or draft one with the writer) and `kids_engine/scenes/epNNN.py`.
2. Check the runner queue first. How It Ticks film chains come first.
3. Actions, kids-film-cpu, episode epNNN, max_parallel 2.
4. When the release is there: `python -m kids_engine.review epNNN epNNN.mp4 timeline.json check.json ../content-engine epNNN-short1.mp4 epNNN-short2.mp4`.

## Waits on Naod

Google account and YouTube channel @GearyTown, Made for Kids setting, phone verification, Buffer connection (then set
status.json "publishing": "on" and the Buffer channel id), and a free USPTO trademark search for "Geary Town".

## Shorts = the whole episode in one-minute parts (owner 2026-12-15 8:49 AM CT)
"If it's a 4 minute video, we make 4 Shorts from it." kids_engine/shorts.py parts(): number of Shorts = episode minutes
(rounded), cut at the end of the line nearest each minute mark, together they are the whole episode in order, each under
3 minutes. Titles say "(Part k of n)". ep001 (185.8 s): part1 0 to 63.0 s, part2 63.0 to 122.1 s ("Can you see it?"),
part3 122.1 to 185.8 s. The 2 old Shorts were cancelled in Buffer (kids_publisher.py "cancel"); parts booked Wed 16, Thu 17,
Fri 18 Dec at 4 PM CT.

## Posting schedule (owner 2026-12-15 11:41 AM CT)
* Full episode every other day, 7:30 AM CT, YouTube API (kids_engine/yt_kids.py GAP_DAYS=2). ep002 targets Thu Dec 17.
* Shorts (owner 11:42 AM): 2 on the episode day (11:30 AM and 3:40 PM CT) and 1 the day after (3:40 PM), so each episode's 3 parts fill its 2 days; for a 4+ minute episode the extra parts take the next free slot. Posted YouTube API: when an episode uploads, each one-minute part is uploaded
  private with its own publish time (schedule_shorts). Buffer is no longer used for Geary (1 post a day limit).
* Budget: about $5 an episode on the Geary Modal account; cheaper renders are being tested.

## ep004 (2026-12-15)
kids_engine/episodes/ep004.json + kids_engine/scenes/ep004.py (adds the Dot model inside the scene file). Local look checks:
`TIMELINE=/tmp/ep4/timeline.json OUT=/tmp/lk4 FRAMES=... SAMPLES=6 SCALE=30 python3.11 kids_engine/scenes/ep004.py`
(timeline from `python -m kids_engine.voice kids_engine/episodes/ep004.json /tmp/ep4 /tmp/kok`). One GPU render on
kids-film-gpu (64 samples, 10 GPUs); GPU only since the Dec 15 cost fix.

Shorts crop (2026-12-15): an episode may set "short_crop": {action: 0..1} so the tall Short window follows the speaker per beat (kids_engine/shorts.py crop_x). Re-cut without rendering: workflow kids-recut-shorts (base release -> kids-<ep>-<run>).
