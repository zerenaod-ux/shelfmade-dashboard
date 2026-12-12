# Studio production display contract

Updated November 17, 2026. Applies to the existing shared phone/laptop app, not a new dashboard.

## Current deployed display
Home and Channels share the How It Ticks card. Status shows verified per-platform publishing and a dated snapshot. Buffer views display their separate source report time. Automatic jobs includes both repositories, with experiments distinguished from daily generation. Review lists and counts use paginated reads. Owner approval for How It Ticks remains manual.

## Full-video design requirements — pending implementation
Use an explicit format badge: Short (40–70 seconds), Original full video (2–5 minutes, native 16:9), or Legacy compilation. Do not label a compilation as the original full pipeline. A new original full video has one topic, one continuous explanation, original narration and landscape scenes, not portrait assets framed by blurred side panels.

In existing cards show title, actual duration, format, source-check time and honest quality state. Generated, inspected, delivered, approved, scheduled and platform-confirmed published are distinct states. A successful technical job is not scientific/aesthetic approval. Unknown or stale data must not become a reassuring zero or green pass. Keep the same app source, navigation and cache-update behavior on phone and laptop. Avoid duplicate screens.

## Documentation links and source of truth
[Current production planner](https://github.com/zerenaod-ux/content-engine/blob/main/docs/PRODUCTION-PLANNER.md)
[Verified status and evidence](https://github.com/zerenaod-ux/content-engine/blob/main/docs/SYSTEM-STATUS.md)

These are design requirements, not a claim that the new full-video generator or every badge is deployed. Existing two long releases are legacy compilations. No owner decision, existing media or publishing setting is changed by this record.


## November 17 — latest verified handover

The live Status card now reads tracked short/full production stages and explicit retry/attention states. The recovery self-test passed automatically on its second attempt; it generated no media. The new hydraulic short technically completed and was delivered, but inspection rejected it as a novelty proof because a plural-title bug let an already covered subject through. Its card and operational status are marked accordingly. Do not label this output a new-topic success. Targeted full-narration repair and plural-aware coverage are saved in the test branch; new cloud proofs still need inspection. No original full video is yet verified. Complete ongoing reference: https://github.com/zerenaod-ux/content-engine/blob/main/docs/RECOVERY-AND-QUALITY-HANDOVER.md . Existing owner decisions and publishing switches remain unchanged.


## Original full-video production — November 18

How It Ticks original full production now creates one system-selected 2–5-minute native landscape explanation instead of joining shorts. The corrected rack-and-pinion output is in Studio awaiting owner review. The preceding direction-error preview was withdrawn with a technical quality hold, without inventing an owner decision. Existing shared Review and Status screens remain the entry points on phone and laptop; no duplicate page is added. Production stage reporting is last-known job state, not owner approval or proof of publication. Auto-approval remains off. Richer daily-short rollout remains unfinished.

The review-filing display polls durable closure and disables repeated decisions after a save is accepted. A standing fifteen-minute Codex health heartbeat is scheduled separately from GitHub recovery. Its unattended operation still needs verification; display it as scheduled, not as an unconditional cloud wake-up guarantee.

## Scanner tab (fifth system, 2026-12-11)
- New bottom tab "Scanner" shows Scanner V2: Live or Off with the last update time, alarms today, hit +10% first vs stopped out, then each alarm as a card (time in ET and CT, type, price, dollars in 5 minutes, stop, result, best and worst move, red flag). Cards that fit the Dec 11 test rule (climb, under $1, $140K+ in 5 minutes, no red flag) get a green border. Big movers with no alarm are listed at the bottom.
- Data: the scanner on the Mac sends a compact status message every 2 minutes to a private ntfy.sh topic (`<topic>-feed`). The tab reads the latest message and refreshes every minute while open. The topic name is never in this public repo: it is saved on the phone once, inside the app: the Scanner tab shows a "Link the scanner" box (Paste, then Link). A `#scanner-feed=<topic>` link also works, but on iPhone a link opens Safari, whose storage is separate from the home-screen app, so the box is the reliable way (fixed 2026-12-11), and on the Mac in Scanner V2's `.env` (`SCANNER_PHONE_TOPIC`).
- Alarms also go to `<topic>` itself, so the free ntfy app can ring on the phone if the owner subscribes.

### Scanner tab features (2026-12-11, owner: keep it clean and simple)
- Recap card: the scanner's evening summary (alarms, hit vs stopped, test-rule score, best moves), sent once after 4 PM ET.
- Each alarm card has two buttons: Chart (opens the stock on moomoo) and Log trade (Buy, Sell, Shares, Save).
- My trades card: total profit or loss, trade count and wins, the last 10 trades with a delete button. Trades stay on this phone only (localStorage `trades`).
- Ring for good alarms: the ntfy app rings only for alarms that fit the test rule (priority 5); other alarms arrive quietly (priority 2); silent (bankruptcy/delisting) alarms are not sent. A Copy scanner code button helps subscribe.
- Layout (owner: beautiful, organized, clear): sections Recap, My trades, Today's alarms (search box + All / Fits rule / Winners filters), Missed movers, Settings. Each alarm card: symbol and price on top, small tags (type, FITS RULE, result), a grid of Time (ET and CT), Traded 5 min, Best, Worst, Stop, then any red flag and the Chart / Log trade buttons. Rule-fitting cards have a green outline.
- Added 2026-12-11 evening: Heating up card (watch-only list from the scanner), Test rule record (fitting alarms that hit +10% first, per day), and the ring hours shown in your time. The test rule now means: climb, under $1, $140K+ in 5 minutes, not silent (red-flag cards still count but show the flag).
- Done for today (2026-12-11): a card under the top tiles. One tap posts `mute <ET date>` to `<topic>-ctl`; the scanner quiets all rings within a minute and they come back by themselves the next day. The same button turns them back on. Rings now run the whole scan day (3 AM to 3 PM Dallas), plus a softer heads-up ring when a stock under $1 starts heating up.
