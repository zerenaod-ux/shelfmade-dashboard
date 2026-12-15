# ShelfMade whiteboard: test switches

**Update 2026-12-14:** Naod approved the creative style (issue 618). WB_HOOK_OPEN and WB_CREATIVE are now ON for every daily ShelfMade Short (repo variable SHELFMADE_CREATIVE=0 turns both off). Long videos are unchanged. Daily Shorts are approved by the autopilot when all checks pass, as before.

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

## Creative final, rounds 2 to 4 (2026-12-14 evening)
Owner: "make it 10/10, review it yourself, fix and remake until it is". Self-review on the real CI renders
(runs 49419827549, 49421937427, 49423381073, 49424448767) with a frame strip every 2 s and close frames at each scene change.
- Round 1 render (code 831b6d4): repeated pictures (two identical fire drops, a second bulb), words colliding with Pip,
  bottom-left of every room empty, long room names shrunk to tiny text.
- Round 2: concrete icon names are drawn from full-colour emoji (CR_EMOJI), and a repeated picture gets an alternate;
  layout keeps Pip's bottom-right corner clear.
- Round 3: pictures spread evenly top to bottom for any count (3, 4 or 5), zig-zag; a repeated emoji is swapped for a
  related one (CR_EMOJI_ALT, e.g. the second door becomes a temple, the second sprout a tree).
- Round 5: the writer is told never to repeat a picture and to label every item (creative only); more related
  alternates (compass, keys, shoes, leaves, books, people) for repeats the writer still makes.
- Round 4: the room name always sits on its own line under the Level tag at full size; the bottom-right picture sits
  further left of Pip.

### The switch for the daily run (APPLIED 2026-12-14 10 PM CT after Naod approved issue 618)
In `.github/workflows/shelfmade-whiteboard.yml`, the build step env:
```
WB_HOOK_OPEN: '1'    # was: only when inputs.hook == 'true' and inputs.test == 'true'
WB_CREATIVE: '1'     # was: only when inputs.creative, inputs.hook and inputs.test are all 'true'
```
`wb_build.hook_open()` already limits both to Shorts (`kind == 'short'`), so long videos stay as they are.
Effect: every daily ShelfMade Short opens on a drawing already in progress, runs 40 to 60 s, uses the creative look
(living pictures, splats, flips, path and dive changes, Pip), no subtitles, voice at -16 LUFS.


## Posting order: new style first, old style is backup (owner 2026-12-15 11:51 AM CT)
* New-style videos always post first. Old-style videos are kept as a BACKUP and post only when no new-style video is
  waiting for that platform (publisher.py: is_creative, backup_old).
* Old-style posts already booked in Buffer come back out one for one as new-style videos wait (never one due within
  90 minutes). They return to the waiting line (publish/state*.json "backup"); nothing is deleted.
* MindLore build gate (story_gate.py) counts only new-style stock, so new-style Shorts keep being built even when many
  old-style videos wait.
* First run 2026-12-15 12:00 CT: ShelfMade 12 old posts taken back (the 12 approved new-style Shorts book after the
  daily limit resets at 6 PM CT); MindLore build of 3 new-style Shorts started.
