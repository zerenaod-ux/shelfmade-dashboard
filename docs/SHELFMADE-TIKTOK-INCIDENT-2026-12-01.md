# ShelfMade TikTok publishing incident — 2026-12-01

## What the live records showed

- The latest checked publisher run at Dec 1, 2026, 6:24 p.m. Chicago time was marked successful by GitHub.
- Its log showed 9 YouTube, 5 Instagram, and 0 TikTok scheduled items already held by Buffer, with 88 approved items waiting (28 TikTok items).
- The publisher built the plan in fixed YouTube, Instagram, TikTok order, then trimmed it to the remaining daily allowance. Earlier networks could consume the allowance before TikTok was considered.
- The same run hit Buffer's per-channel limit: after one YouTube post raised its queue to 10, the next create request was rejected with “Scheduled posts limit reached. You have 10 scheduled posts out of 10 allowed.”
- The rejection was only printed; it did not fail the publisher job. The phone alert checks failed GitHub workflows and new review cards, so this partial handoff was invisible to it.
- Internal records show the last TikTok items handed to Buffer were scheduled Nov 24. The connected Metricool scheduled-post query returned no upcoming ShelfMade posts for Nov 24–Dec 3. This confirms no current scheduled TikTok booking in that source; the system does not provide a reliable past-published TikTok history in this check.

## Permanent corrections

- Trim the daily plan by earliest due time across all networks, so an iteration-order bias cannot starve TikTok.
- Match the publisher's per-channel Buffer capacity to the observed 10-post limit.
- Treat any rejected create request as a failed workflow after saving successful state. The existing alert job can then notify on the failure instead of reporting a green run.
- Keep existing post IDs in the durable completion ledger. Do not replay items already handed off; no posts were manually scheduled as part of this investigation.

## Verification status

The publisher fairness regression workflow passed on Dec 1, 2026, at 6:55 p.m. Chicago time. This verifies the balancing and cap tests. No new TikTok post was sent during the fix, so a subsequent publisher run must confirm a successful real TikTok handoff before posting is declared restored. The last live schedule query showed no upcoming ShelfMade posts; platform history was not available through that check.
