#!/bin/bash
# Picture check + remake for one storybook story (used by doodles-storybook.yml and doodles-sb-fix.yml).
# usage: picture_fix.sh <work dir with story.json> <stills dir> <story id> <max Kaggle queue minutes>
set -e
W="$1"; ST="$2"; ID="$3"; QMIN="${4:-90}"
case "$ID" in *[!A-Za-z0-9_-]*) echo bad; exit 1;; esac
python systems/doodles/stations/build/storybook/daily.py check "$W" "$ST"
python systems/doodles/stations/build/storybook/picture_check.py check "$W/story.json" "$ST" "$W/pics.json" | tee "$W/pics.log"
grep -q 'remake:' "$W/pics.log" || exit 0
F=doodles_engine/cutout/sb/fix/$ID; mkdir -p $F; cp "$ST/master_0.png" $F/master_0.png
# 2026-12-22: a failed picture is also drawn from the nearest earlier picture that passed (it already holds the props).
# Those source pictures go on a release (not into git: they are 2.6 MB each), and the Kaggle kernel downloads them from
# there. No GH_TOKEN, or the upload fails: remakes are drawn from the opening picture only, as before.
SRC_BASE=""
SRCS=$(python systems/doodles/stations/build/storybook/picture_check.py sources "$W/story.json" "$W/pics.json" | grep -E '^[A-Za-z0-9_]+$' || true)
if [ -n "$SRCS" ] && [ -n "$GH_TOKEN" ]; then
  REL="doodles-sbsrc-$ID-$(date +%s)"; FILES=""
  for s in $SRCS; do [ -f "$ST/$s.png" ] && FILES="$FILES $ST/$s.png"; done
  if [ -n "$FILES" ] && gh release create "$REL" $FILES --prerelease --title "Doodles storybook $ID remake sources" --notes "Earlier pictures that passed the check; remakes are drawn from them. Not a video."; then
    SRC_BASE="https://github.com/${GITHUB_REPOSITORY:-zerenaod-ux/shelfmade-dashboard}/releases/download/$REL/"
  else echo "remake sources not uploaded; remakes are drawn from the opening picture only"; fi
fi
python systems/doodles/stations/build/storybook/picture_check.py jobs "$W/story.json" "$W/pics.json" "sb/fix/$ID/master_0.png" $F/jobs.json "$SRC_BASE"
git config user.name 'doodles-bot'; git config user.email 'bot@users.noreply.github.com'
# 2026-12-18: -f because .gitignore hides *.png; without it master_0.png never reached GitHub, so every remake run on Kaggle died with a 404
git add -f $F && git commit -qm "doodles storybook: remake stills for $ID (picture check)"
for i in 1 2 3 4 5; do git pull -q --rebase --autostash origin master && git push -q origin HEAD:master && break; sleep 6; done
sleep 20
# 2026-12-26: remakes go through the machine chooser too (stills_machine.py). When the second machine drew this story's
# stills, the remakes are drawn there as well: Kaggle is not asked a second time in the same run, and all pictures of
# one video come from one machine. Before: kaggle_stills.sh with its own 90 minute wait (run 52019587735 waited 55
# minutes here, drew for 72 more and was cut off by the job's time limit).
MF="${DOODLES_MACHINE_FILE:-$W/STILLS_MACHINE.txt}"
if [ -z "$DOODLES_STILLS_MACHINE" ] && grep -q '^stills: second machine' "$MF" 2>/dev/null; then export DOODLES_STILLS_MACHINE=cpu; fi
if DOODLES_STILLS_ROLE=remake DOODLES_MACHINE_FILE="$MF" python systems/doodles/stations/build/storybook/stills_machine.py "sb/fix/$ID/jobs.json" "$W/fix" minddoodles/doodles-storybook "$QMIN"; then :; else echo "remake run failed; mismatched stills fall back"; mkdir -p "$W/fix"; fi
python systems/doodles/stations/build/storybook/picture_check.py pick "$W/story.json" "$ST" "$W/pics.json" "$W/fix" | tee -a "$W/pics.log"
