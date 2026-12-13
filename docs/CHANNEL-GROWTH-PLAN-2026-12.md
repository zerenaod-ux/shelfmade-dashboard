# ShelfMade and MindLore growth plan (2026-12-12)

Owner: "ShelfMade and MindLore are very weak after almost a year. It's up to you now."
Data: `data/analytics/shelfmade.json`, `data/analytics/mindlore.json` (collected 2026-12-12), vidIQ ShelfMade analytics Nov 12 to Dec 11.

## ShelfMade (11 subscribers, 230 public videos, 4,409 views)
- Shorts 0-30 s: median 22 views, about 50% watched. Shorts 31-45 s: median 4. Long videos: median 4 views, 9% watched.
- Every top video named a classic book or author: Studies In Pessimism 415, Know Your Enemy 138, The Art of War 106, Tao Te Ching 84.
- Titles with a question mark: median 4 views vs 23 without.
- Monthly median views fell: Oct 19, Nov 9, Dec 5.5.
- Cause found: the Dec 9 fixes (books only, 18-38 s Shorts) were right, but 43 approved science Shorts (bridges, penguins, dishwashers...) were still in the posting queue, so the channel kept posting off-brand videos. The book Shorts were also renamed "How Thoughts Shape Your Reality" by the title rule, which hid the book name.

### Changes (live)
1. Off-brand Shorts parked: 43 queue items moved to `publish/approved-parked-offbrand.json` (nothing deleted). The queue now holds book Shorts only.
2. ShelfMade titles lead with the author or book: "Epictetus: Focus On What You Control 🗝" (`title_rule.py`, SM_RULE). 33 queued items retitled from their own first line.
3. Kept: books-only topics and 18-38 s Shorts (from Dec 9). Long videos stay scheduled (owner's earlier choice); their science backlog is noted, not removed.

## MindLore (12 subscribers, 204 public videos, 8,556 views)
- Rising: monthly median views Oct 14.5, Nov 19.5, Dec 42.
- Winners are everyday "Why you..." psychology with an emoji: Your Kids Expect Shock 1,023; Why Direct Glares Make Cheeks Warm 283; Why You Stare Inside The Fridge 255; Why Songs Get Stuck 231.
- Why/How titles median 42.5 vs 26; emoji titles 52 vs 25.5; 31-45 s Shorts median 53 vs 29 for 46-60 s.
- The Dec 9 change (about 30 s Shorts, Why/How search titles) is already working.

### Changes
- None to the format: keep the course and measure. (The duplicate "Why we notice so little..." rows are one long video listed twice in the analytics file, not two uploads.)

## Test window
Two weeks, Dec 12 to Dec 26. Success = ShelfMade Shorts median above 20 views and MindLore December median holding above 40. Review on Dec 26.


## MindLore: half proven, half new (owner, Dec 13, 4:27 PM CT)
- Before: only 1 Short in 4 used the learned topic ranking, and that ranking only looked at themes not used lately, so it
  rarely picked anything proven.
- Now (`story_short.py` `proven_theme`): half of MindLore's Shorts write a NEW feeling or habit in the same style as one of
  our own top Shorts (from `data/analytics/summary.json`, 120+ views, titles starting Why/How/You/Your). Today that means
  "Why Altruism Makes Your Chest Warm" (745), "Why Old Scents Unlock Deep Memories" (348) and "Your Kids Expect Shock" (1,024).
  The other half stay brand new ideas. The no-repeat rules still apply (different from the last 10 titles).
- Each history item records `proven` (the Short it built on), so the review can compare proven vs new views.

## First-second rule for ALL systems (owner, Dec 13, 5:12 PM CT)
From the How It Ticks research (content-engine docs/vidiq/WHY-WE-STOP-AT-1300-2026-12-13.md): Shorts are tested on a small
audience first and stop when people swipe in the first 1-2 seconds. The voice stays on; the PICTURE must also make sense to
someone scrolling with the sound off.
- How It Ticks: moving at frame 1, visible problem, each part as the fix, kid words, payoff ending, loop (director and machine
  writer prompts; three test videos building).
- MindLore and ShelfMade (`story_short.py`): SILENT HOOK rule: the hook is shown big from frame 1, so it names an everyday
  moment viewers picture at once; explained like to a curious 10-year-old; payoff ending.
- Doodles (`story_writer.py`): shot 1 shows the funny problem with the body; it plays silently first (action beat).
