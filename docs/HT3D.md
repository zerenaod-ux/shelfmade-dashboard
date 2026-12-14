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
