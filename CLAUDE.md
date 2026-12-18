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
