# Working rules

Read and follow PRIVACY-RULES.md before any change (owner rule, 2026-12-16). Run its check before every push to a public repo. New docs go to the private docs repo.

Docs and the work log live in the PRIVATE repo zerenaod-ux/studio-private (moved 2026-12-16). Never add docs here.

## Notes rule (owner, 2026-12-18) — NON-NEGOTIABLE

Every change updates its notes IN THE SAME CHANGE. Not afterwards, not in a follow-up commit.
A note that outlived the thing it described is a lie the next person acts on.

What this cost us, and why the rule exists: a Dec 9 note said 66-second Doodles Shorts kept only 18-27% of
viewers. That is RETENTION PERCENT, not views. The length was cut to 22-40 s on the strength of it, views
fell from 277 to single digits, and the note was never revisited. On Dec 18 it was still being quoted back
to the owner as a reason not to go longer. The code was not wrong. The note was simply old, and nobody
had written down what happened next.

So, with every change:
  1. Update the note or doc that the change makes untrue, in the same edit.
  2. Write the NUMBER and the DATE the decision rests on, and say which metric it is (views? retention?
     watch time?). A bare percentage with no metric named is how this went wrong.
  3. When a past decision turns out to be wrong, say so in the note. Do not quietly overwrite it.

## How It Ticks 3D: Blender's log (2026-12-18)

`ht3d-film-cpu.yml` used to pipe Blender straight into `grep -E 'RENDER_SECONDS|DEVICE|Error|Traceback'`, so
everything else Blender printed was discarded AT THE PIPE. That is why the BEAT TABLE added to
`motion_modal/scenes/ht3d_build.py` to diagnose the empty opening never reached anyone. It was recorded at the
time as "the workflow does not save Blender's stdout". That was wrong: it was filtering it, three lines into the
step.

Now the full log goes to `blender-<chunk>.log` and is uploaded as artifact `blender-log-<chunk>`, kept 7 days.
The console still shows the same four patterns plus the beat table.

If you add a diagnostic print to a Blender scene script, check it against that grep first, or it will vanish and
you will spend a build finding out.

### 2026-12-18 addendum: artifacts cannot be read from the agent workspace

Build logs and files meant to be READ here must go on a RELEASE, not an artifact. Artifact downloads resolve to
productionresultssa*.blob.core.windows.net, which this workspace is not allowed to reach (HTTP 403). Releases are
reachable. This was already known and written down, and the first version of the Blender-log fix used an artifact
anyway, costing a build to find out. The artifact upload is kept as well, because the runner-side download is what
collects the files for the release.

## How It Ticks 3D: before a scene is written or rendered (2026-12-19, owner: "strong rules that this would not happen again")

What happened: the tape measure showcase took four full renders (about 11 hours of machine time). Render 1 to 3 had a
hand in them, against the owner's rule of 2026-12-15 ("don't put a person"); nobody re-read the rule. Renders 1, 2 and
4 were judged for brightness on a local preview that reads brighter than the real renderer; render 4 came out dim.

So, every time, in this order:
  1. READ THE RULES FIRST. The owner's How It Ticks rules live in the private docs repo: howitticks/rules.yml and
     shelfmade-dashboard/docs/HT3D.md. No people, no hands, no faces. Realistic and shiny. Build from zero.
  2. LOOK CHECK BEFORE A FULL RENDER. Run `ht3d-film-cpu` with the `frames` input (8 frames across the film, a few
     minutes) and read the frames from its release. Never judge brightness on a local preview: Blender 5 here reads
     about 50 of 255 brighter than Blender 4.2 on the runners (measured 2026-12-19).
  3. NO FULL RENDER until the look check passes: nothing that breaks a rule in any frame, average brightness at the
     target written in rules.yml. A full render is 3 h 14 min at 12 jobs (measured). Batch every fix into ONE render.
  4. THE DELIVERY JOB MEASURES, not the eye: content-engine publish/ht3d_cpu_deliver.py writes the film's brightness on
     the review card, refuses a film that is far too dark, and opens the card only once the file is live on the site.

## Variety guard: covers and titles always different (owner, 2026-12-20 2:49 to 2:52 PM CT) — STRICT, every channel

Owner: "the first picture it shows without clicking (the cover) and the title should always be different ... all the
hundreds of videos look like one video ... not only long videos, everywhere, Shorts too ... followed strictly from now on."
`systems/shared/variety_guard.py` enforces it in every YouTube upload step (tools/yt_direct.py, tools/yt_ht.py,
yt_publish.py): each upload gets a cover picked to differ from the channel's last 20 covers (pHash distance, threshold in
each `systems/<brand>/rules.yml`), and a title that opens like, or repeats the topic of, one of the last 10 is held.
Any new upload path MUST call it, and its history (data/variety/<brand>.json) must be committed by the job.
Never turn it off or lower its settings without the owner's word.

## How It Ticks: every film bright, moving and different (owner, 2026-12-22 5:50 AM CT)

What happened: the owner reviewed garage door, differential and pull starter and found the picture "not impressive",
the ending "this is why" in all three "boring", and missed "the details of the 3D and the zoom in, zoom out clearly":
"It should be always creative, and it should be always different." Measured on those films (ffmpeg signalstats, 0 to
255): brightness 141, 103 and 90 against a target of 115 that was only printed on the card (the stop line was 50), and
colour saturation 9, 4 and 23. 18 of 45 scripts ended on the unfinished loop line "Which is why"; he had already asked
about it on 2026-12-19 and nothing was changed then.

Now ENFORCED in `ht3d-film-cpu.yml` (numbers live in `systems/howitticks/rules.yml`):
  1. ENDINGS AND IDEAS: `tools/ht3d_variety.py check <topic>` runs before a full render. A whole last sentence, no
     "which is why" / "that's why", not shaped like the last 10 films, an `ending_type` that changes, and a
     `visual_idea` the last 5 films did not use. The render job writes each film into
     `data/howitticks/variety-ledger.json`. Never edit that ledger by hand.
  2. LOOK: `motion_modal/scenes/ht3d_common.py` LOOK v2 (coloured backdrop per film, warm key, coloured rim, strip
     lights, surface grain). The look job measures 8 real frames, SETS the exposure (`tools/ht3d_gate.py expose`), renders
     them again and only then judges: brightness line 115, colour line 12. Never set brightness by eye or on a local preview.
  3. CAMERA: `motion_modal/scenes/ht3d_camplan.py` gives every film a real push-in on the key part and a pull-back to the
     whole machine, plus its visual idea. The scene prints `CAMERA CHECK ...` and the gate reads it.
  4. `tools/ht3d_daily.py` passes over a film a gate refused, so one script cannot hold the queue.

When you write a new script: give it `ending_type` and `visual_idea`, and run
`python tools/ht3d_variety.py queue <topics in render order>` before pushing. When you write a new scene: pick colours
that are not grey on grey, and name the part's beat in the script's `keywords` so the camera knows where to push in.
The old look and camera are parked behind `HT3D_LOOK=v1`; the old endings are kept in each script as
`ending_before_2026_12_22`.

## How It Ticks: a close-up shows the part with NOTHING over it (owner, 2026-12-23 6:44 AM CT)

Owner, on the pull starter film: "when the video starts to tell about the detail ... there is a lighter plastic thing
covered the camera. It doesn't fully open the cover ... this should be always removed and fully 100% the item what it
is talking should be clearly seen."

ENFORCED for every film in `motion_modal/scenes/ht3d_build.py` (move_cam) with `ht3d_camplan.clear_factor`: every
see-through cover (`xray(...)`, or `mat(..., alpha=..., clear=True)`) is fully gone whenever the camera's zoom is 1.6
times the film's widest shot or more, and is back in the wide shots. The render prints `CLEAR CHECK covers=N ...`.
When you write a scene: anything see-through that sits between the camera and a part the film talks about must be an
`xray(...)` or carry `clear=True`. Never leave a tinted disc, shell or glass over the part in a close-up. A look check
must include one frame of each close-up beat, and you look at it before any full render.
`HT3D_CLEAR_CLOSEUPS=0` gives the old behaviour (parked, not deleted).

## How It Ticks: always Andrew, never a question opener (owner, 2026-12-20 6:23 PM CT)

Every How It Ticks film, Short or long, is voiced by Andrew and opens by saying the surprising thing, never with a
question word (Why/How/What/Did/Do/Does/Is/Can...). Enforced in tools/ht3d_voice.py (exits; no silent Bella fallback)
and in content-engine publish/ht3d_voice_gate.py (refuses the card and the re-voice delivery; Andrew measures 110 to 125 Hz,
Bella 190+). A booked Buffer post keeps its old file: after any voice change, run content-engine ce-swap-voice-posts.

## Tests: one command (2026-12-21)

`python3 tools/test_all.py` runs the WHOLE suite the same way everywhere, and the `test-all` workflow runs it on every
push that touches Python. Do not run `pytest .` or `pytest tests systems` and count the failures: on 2026-12-21 two
helpers did, got 32 and 123, and neither was true (the systems share module names such as `status` and `rules`, so in
one process they break each other; each system passes alone).

A red test is fixed in the code or in the test, or parked under `tests/parked/` with its reason. One that must wait
goes in `tests/KNOWN-RED.json` with its class and its reason; the command fails when that list stops being true.
A test must never read a live config file for the number it checks (five tests did, and went red when the config
changed) and must never write a real file (two tests were using up real posting slots).

## How It Ticks: scenes from ready parts (2026-12-27, first used by light_switch)

A new film's picture can be DESCRIBED instead of hand-written: `motion_modal/scenes/<topic>.py` is three lines, and the picture
comes from `motion_modal/scenes/<topic>.scene.json` (parts with their measures, groups that move, what each beat is about and
what moves) plus `ht3d_parts.py` (the language, every camera worked out from the parts' sizes, the checks; plain Python, the
language reference is its docstring) and `ht3d_compile.py` (builds it in Blender with the same kit as the hand-written scenes,
so LOOK v2, the camera plan, clear close-ups, the gates and the self-repair are unchanged).
Before ANY render of such a film run `python3 tools/ht3d_dry_run.py <topic>` and get 0 problems. It checks: nothing sits
inside another part, the whole machine is in the first shot, the part a beat is about is fully inside the picture at the
closest the camera gets, big enough at the widest, nothing solid stands in front of it, something moves in every beat, and no
part is named like a person or a hand. Since 2026-12-29 also: nothing hangs in the air (every solid part reaches the ground through
parts that touch; a see-through cover does not count, close-ups take it off). `ht3d-film-cpu` runs it by itself before any machine time.
Why (owner on the doorbell film, 2026-12-27): parts were cut by the frame, a tone bar stood between the camera and the coil,
and the opening was an empty wall. Those came from placing each camera by feel in 48 hand-written scenes.
Fix a picture in the scene file (places, what a beat is about, moves), never in the three-line file; when the dry run did not
catch a fault, add the check to `ht3d_parts.check` in the same change. A new kind of part goes in `ht3d_parts.half` (its
size) AND `ht3d_compile.build_part` (its build) from the same numbers. The 48 hand-written scenes stay as they are.

## How It Ticks: a sunny real world and big close-ups, never a coloured box (owner, 2026-12-28 10:38 PM CT)

Owner, after skipping the desk lamp film in his app: "very ugly ... a small space with different color backgrounds ... the roller
coaster was amazing, the brightness, the color, the background ... the pencil: how big the pencil was ... the zoom shows the full
screen. From now on the system should follow those, and the videos in process too." Cause: the Dec 14 films (coaster_clack,
escalator, water_tower) open in a real sunny place with sky(); the Dec 16 build-style batch stands one object in studio() on a
backdrop, and LOOK v2 (Dec 22) only coloured that backdrop. The Dec 19 views study already said it: 1000+ view Shorts opened on a
living everyday moment, the ones under 160 views on a lone object in a studio.
Now LOOK v3 is the default (`motion_modal/scenes/ht3d_common.py` sunny_world): every studio() call builds blue sky, sun, a light
wooden table, a lawn and trees, and `ht3d_camplan.BIG_CLOSE` zooms every closer shot 1.35x so the part fills the screen. A new
scene never builds a plain backdrop room. Since 2026-12-30 the camera sees one clear sky blue instead of the dim sky texture (it came out dark grey
above the lawn in the first films); the render prints `SKY CHECK ...`; `HT3D_SKY_CAM=off` parks it. `HT3D_LOOK=v2` (or a script's `look_v2: true`) gives the Dec 22 look back; nothing deleted.
