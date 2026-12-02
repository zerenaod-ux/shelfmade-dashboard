# ShelfMade TikTok publishing incident — 2026-12-01

## What the live records show

- The latest checked publisher run at Dec 1, 2026, 6:24 p.m. Chicago time was marked successful by GitHub.
- Its log showed 9 YouTube, 5 Instagram, and 0 TikTok scheduled items already held by Buffer, with 88 approved items waiting (28 TikTok items).
- The publisher builds the plan in fixed YouTube, Instagram, TikTok order, then trims it to the remaining daily allowance. That lets earlier networks consume the allowance before TikTok is considered.
- The same run hit Buffer's per-channel limit: after one YouTube post raised its queue to 10, the next create request was rejected with “Scheduled posts limit reached. You have 10 scheduled posts out of 10 allowed.”
- The rejection was only printed; it did not fail the publisher job. The phone alert checks failed GitHub workflows and new review cards, so this partial handoff was invisible to it.
- Internal records show the last TikTok items handed to Buffer were scheduled Nov 24. The connected Metricool scheduled-post query returned no upcoming ShelfMade posts for Nov 24–Dec 3. This confirms no current scheduled TikTok booking in that source; the system does not provide a reliable past-published TikTok history in this check.

## Permanent corrections

- Trim the daily plan by earliest due time across all networks, so an iteration-order bias cannot starve TikTok.
- Match the publisher's per-channel Buffer capacity to the observed 10-post limit.
- Treat any rejected create request as a failed workflow after saving state. The existing alert job can then notify on the failure instead of reporting a green run.
- Keep existing post IDs in the durable completion ledger. Do not replay items already handed off; no posts were manually scheduled as part of this investigation.

## Verification status

The code and regression check are being committed now. They must pass the repository's cloud check before the next scheduled publisher run is counted as verified. The last live schedule query returned no upcoming ShelfMade posts; no new TikTok post was sent during this investigation.
