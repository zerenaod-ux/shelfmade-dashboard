# ShelfMade whiteboard: test switches (not in the daily run)

The daily run (shelfmade-whiteboard.yml schedule) never sets these. They only work on a manual run with `test=true`,
and a test release (tag `wbtest-...`) is never picked up for review or posting.

## WB_HOOK_OPEN (input `hook=true`, 2026-12-14)
Shorts only. No title card: frame 1 is the first picture already being drawn, close up. Voice at 0.0 s. Bigger rooms.
No subscribe card: the last 0.4 s melts back into frame 1, so the replay loops. 40 to 60 s (3 panels x 4 sentences).

## WB_CREATIVE (input `creative=true`, needs `hook=true` and `test=true`, 2026-12-14)
Owner's note on the hook test: "boring; draws one room, walks through a door, draws the next; the figure looks flat;
I want blot blot drawing creativity". Code: `wb_creative.py` plus the CREATIVE branches in `canvas_whiteboard.py`.
1. Living pictures: after a picture is drawn it loops a small motion (bounce, wobble, pulse, buzz in bursts, swing).
   A later arrow or cross over a picture freezes it, so the mark is never covered.
2. Ink: a paint splat with droplets spreads behind every finished picture in 0.3 s (each blot its own colour, only on
   empty paper, never over ink); the pencil adds scribble shading under each picture.
3. Camera: a zoom punch on every finished picture, a bigger punch and a small shake on big lines.
4. Scene changes rotate: page flip, the pencil drawing a wavy path into the next room (camera pans with it), and a dive
   into the last picture with a white flash. The door walk and the scout are off in this mode.
5. Pip, a doodle buddy with a face, stands in the empty bottom corner: happy, shocked or thinking with each sentence,
   points at the newest picture, waves, hops on big lines, blinks.
6. The pencil never stops: between pictures it doodles small loops beside the last drawing.
7. Faster script: 4 panels x 4 short sentences (6 to 9 words), so a new picture lands every 2 to 3 s.
8. Sound: a soft blop for each splat and a whoosh for each scene change; the voice is normalised to -16 LUFS.
Captions stay as in the daily run (they sit below Pip and the pictures).
Tests: `tests/test_wb_creative.py`.
