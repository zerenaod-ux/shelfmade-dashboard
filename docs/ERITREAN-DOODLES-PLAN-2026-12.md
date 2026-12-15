# Eritrean Doodles (Tigrinya): plan

> Name (owner 2026-12-15): **Eri-Doodles**. Use this name everywhere (repo zerenaod-ux/Eri-Doodles, channel, docs).

Owner idea, Dec 11, 2026, 2:10 PM CT: copy the Doodles system into a new channel. Same pipeline, but the characters look Eritrean, the language is Tigrinya, and the characters move and act more.

## Decisions so far
- Reuse the Doodles pipeline: story, voice, characters, lip-sync, render, review, publish.
- New original characters with Eritrean looks, clothes and home settings (they replace Leo and Mia in this channel only).
- The owner checks the Tigrinya script and voice of every test video himself (confirmed Dec 11).
- Start only after the English Doodles fix (commit c9f2ad2, Dec 11) has held for 1 to 2 days.

## Open risks
1. **Voice.** Meta MMS Tigrinya TTS (`facebook/mms-tts-tir`) is free but licensed CC-BY-NC-4.0: fine for tests, not for a monetized channel. Check Piper community Tigrinya voices (license and sound) and any paid option.
2. **Script writing.** The free AI models the system uses are weak in Tigrinya, and Google does not list Tigrinya as a supported Gemini language. Every script needs the owner's check at first.
3. **Lip-sync.** It works from audio, so Tigrinya should work. Confirm on the first test video.
4. **Movement.** Today Doodles mostly animates mouths and faces. More body movement is a separate upgrade that would also help the English channel.

## Steps
1. Confirm the English Doodles fix (Dec 12 to 13).
2. Compare Tigrinya voice options and pick one for testing.
3. Design two Eritrean characters and one setting.
4. Write one short Tigrinya story; the owner checks it.
5. Render one test video into the review app; the owner checks voice, words and look.
6. If approved, set up the channel, schedule and publishing.

## Status: parked (Dec 11, 3:10 PM CT)
Two test clips were made (flat-drawn people, then a big camel and a tiny mouse). The owner found the flat drawing not good enough and wants real AI video animation. AI video costs vidIQ credits that the channel checks need, so the owner parked the idea to focus on the five existing systems. The test code stays in `eritrean_test/`.

## Voice hunt (2026-12-15, owner: "hunt first", then "I can record myself")
Owner now records the test narration himself (9-line Dawit camel / Selam mouse coffee script sent in chat). AI voices are the backup.
Tested with 3 kids lines (greeting, silly goat joke, counting 1-5). Samples: data/eritrean-doodles/voice-tests/ (workflow tigrinya-voice-hunt).
| Option | Tigrinya? | Cost | License for a monetized channel | Result |
|---|---|---|---|---|
| Gemini 3.8 Flash TTS (voices Kore, Puck, Leda) | yes (listed, works) | about $0.03 per minute of audio (paid tier $20 per 1M audio tokens; ~1,500 tokens a minute); key already in secrets | Gemini API paid output can be used commercially | Kore transcribed back almost word for word (one word slipped); rated very clear. Best AI option. |
| Meta MMS-TTS (facebook/mms-tts-tir) | yes | free | CC-BY-NC 4.0: NOT allowed on a monetized channel | robotic; test only |
| ElevenLabs Eleven v4 | listed (ti) | paid plan needed for commercial use (Starter and up) | yes on paid plans | not tested (no key) |
| Google Cloud TTS, Azure Neural TTS | not found in their lists | - | - | no |
| Piper (TigrinyaNLP) | train-your-own only, no ready voice | ~$150 GPU to train | unclear | skipped |
Plan: owner's own voice first (cleaned up, pitch shifted for each animal). If he prefers AI, use Gemini Kore, with the owner checking every line.

## Clip to animals: how it works (2026-12-15, first test: Yonas Maynas "SARYAM", 73 s)
Owner rule: $0 cost. Only free tools: GitHub runners, free Kaggle GPU, local ffmpeg/OpenCV. No paid Gemini, TTS or image calls.
1. **Fetch the clip** (GitHub runner, yt-dlp): workflow `clip-fetch.yml` (inputs: url, name). Saves `data/eritrean-doodles/clips/<name>.mp4` and `<name>.txt` (uploader, title, length). Time: 1 min.
2. **Find the shots**: ffmpeg scene detection (`select='gt(scene,0.25)'`) gives the clip's own cut times; a 1-frame-per-second contact sheet shows who is on screen and what they do. Long shots with a pose change get two stills. Test 1: 21 shots.
3. **Key frames**: one frame per shot, saved to `doodles_engine/cutout/sb/<test>/sNN.jpg` (public repo, the Kaggle kernel downloads them).
4. **Cartoon stills** (free Kaggle GPU, FLUX.2 klein 4B): jobs file `doodles_engine/cutout/stills_jobs_<test>.json`, workflow `doodles-stills.yml` (input jobs). Each job edits its real frame: every person becomes a cartoon animal, same pose, gesture, face, framing and room. Fixed character text in every prompt so they stay the same: man = TOBI the donkey (grey-brown fur, ears out of a dark grey beanie, salmon-pink polo, navy apron); boy = KIDU the goat kid (white fur, brown patches, tiny horns, grey zip jacket, jeans). 2 seeds per shot, the best is picked. Output: release `doodles-stills-<run>`. Time: about 40 to 60 min with the Kaggle queue.
5. **Voice**: the clip's own audio, kept whole: light denoise (afftdn), highpass 70 Hz, loudnorm -16 LUFS, stereo 48 kHz.
6. **Film**: `doodles_engine/storybook/from_clip.py SHOTS.json STILLS_DIR VOICE.wav OUT.mp4` cuts the stills on the clip's own cut times with the storybook camera moves (push, pull, pan; no fake mouths), 1080x1920, 30 fps, end card "Voice: <creator>".
7. **Review**: contact sheet + timing check, then a private file to Naod. Saved in `data/eritrean-doodles/tests/`. Never posted, never queued.
8. **Flag risk**: the audio is the creator's recording. Content ID and the creator's report can still catch it. Safer: Naod re-records the lines in his own voice, or gets the creator's yes.
`ed-clip.yml` + `tools/ed_clip_beats.py` (Gemini speaker list) exist but are NOT used: Gemini bills money. The first run was cancelled before any call.

### Test 1 result (2026-12-15 16:00 CT)
- Film: `data/eritrean-doodles/tests/ed-test1-yonas.mp4` (73 s, 1080x1920, original voice, -15 LUFS stereo). Shot list `tests/ed1/shots.json`, chosen stills `tests/ed1/*.png`.
- Cost: $0 (GitHub runners, free Kaggle GPU run doodles-stills 49640074311, local render 43 s). Time: about 1 h 30 min, most of it the Kaggle queue and render.
- Good: the cartoon pictures copy each real moment's pose, face and framing; cuts land on the clip's own cuts, so the voices always match who is on screen.
- Weak (honest): pictures are still, so big moves (walking down the stairs, the dance) do not move; two shots hold one picture for 7 to 8 s; the goat kid's patches and horns vary a little between shots. Two stills (s13, s14) had an extra wrong animal and were fixed by cropping.
- Next ideas (free): split long shots with a second pose still; a fixed character sheet image as the source for the goat to keep him identical.
