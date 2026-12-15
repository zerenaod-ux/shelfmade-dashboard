# Studio app: same cards for every system, and the First 24 hours scorecard

Added 2026-12-14 (Naod asked 8:26 PM CT).

## Same cards for every system

Before this change, How It Ticks used its own cards:

- Home showed "confirmed published posts" and "N published / scheduled" instead of total views, "+N today", subscribers and per-platform views.
- Status showed "Published / Scheduled / Ready" instead of "Past slots / Scheduled / Waiting", with no "Booked until" or "Last scheduled time".

The reason was data: How It Ticks had no YouTube API token, so it had no `data/analytics/howitticks.json` and no `howitticks/*` rows in `data/daily/history.json`.

Now:

- `public_stats.py` reads the public How It Ticks YouTube pages (no sign-in) and writes `data/analytics/howitticks.json` in the same shape as the other systems.
- `daily_report.py` includes How It Ticks. YouTube numbers come from that file. TikTok and Instagram numbers come from content-engine `data/scenes/publishing-status.json` (Buffer metrics already saved there; no new Buffer calls).
- Home uses the same card (`brandCard`) for every system. How It Ticks falls back to its old card only if no `howitticks/youtube` numbers exist yet.
- Status uses the same card (`brandHealth`) for every system. For How It Ticks the booking list is content-engine `publish/state.json` and the approved list is the "saved" videos in `data/scenes/review/index.json` (one entry per platform). The detailed "How It Ticks: every post, by platform" card is still under Checks.
- Geary Town (kids channel) has the same Home card, Status card and scorecard row. Every platform says "Not set up yet" until the accounts exist. To switch it on later: remove `soon:true` from its `BR` entry in `docs/app/index.html`, add its `s`/`a` files and `LINKS`, and add its channel to `CHANNELS` in `public_stats.py`.

## First 24 hours scorecard (Home)

- Job: `.github/workflows/public-stats.yml`, every 6 hours (01:05, 07:05, 13:05, 19:05 UTC). Free GitHub runner. No Buffer, no paid service.
- Source: each channel's public YouTube feed (`feeds/videos.xml?channel_id=...`), which has exact views and likes for the newest 15 videos. For How It Ticks it also reads the public Shorts page and watch pages.
- Readings are kept in `data/scorecard/samples.json`. The 24 hour value is the straight line between the reading before 24 hours (or zero at publish time) and the first reading after it. If no reading is within 12 hours after the 24 hour mark, the video gets no 24 hour value.
- Output: `docs/app/scorecard.json`. The card shows average views and likes at 24 hours per system and style (How It Ticks: 3D vs Older style; MindLore and ShelfMade: Creative vs Older style), plus a list of each new video.
- Style tags: How It Ticks 3D comes from content-engine `videos.json` entries whose `topic_key` ends in `-3d`, matched to the YouTube video by title or by its booked YouTube time (within 20 minutes), because titles are often rewritten at publish time. Creative comes from approved items with `style: creative` and `data/mindlore/creative-titles.json`.

## Not available

- TikTok and Instagram do not show per-video numbers without sign-in, so the scorecard is YouTube only. The card says so.
- A new video needs readings on both sides of its 24 hour mark, so the first values show about a day after the job starts.
