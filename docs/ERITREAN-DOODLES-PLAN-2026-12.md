# Eritrean Doodles (Tigrinya): plan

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
