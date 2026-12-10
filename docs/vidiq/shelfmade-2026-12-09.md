# ShelfMade: the problem and the plan (Dec 9, 2026)

Source: vidIQ connected as the ShelfMade account, channel UCI4dLh_Uz4HrNq7NOetzbxQ (@shelfmadedaily).
Channel: 224 videos, 4,434 views, 11 subscribers. Data: Sep 1 to Dec 10, 2026.

## The problem in one line
ShelfMade drifted away from what worked. Its best videos were short, bold lines from classic books (19 to 26 s).
Today it posts generic science Shorts (41 to 55 s, "How Mangroves Outsmart Salt Water") that get 0 to 20 views,
plus 9 minute long videos that get 0 to 4 views.

## Why it happens
1. **Lost its identity.** The name says books. All 5 best videos are classic books: Schopenhauer (415 views, 4 shares, 3 subs),
   Sun Tzu "Know your enemy" (138), Art of War 3 lessons (106), Arnold Bennett (98). Recent videos cover sleep, ants,
   coffee, QR codes: topics MindLore and How It Ticks already cover, and other channels do better.
2. **Twice as long as the winners.** Winners ran 19 to 26 s and kept 60 to 70% watched. New Shorts run 41 to 55 s.
3. **The hit opened with a dark, bold claim.** "Schopenhauer said suffering is the only thing that proves you are alive."
   Plain quote titles ("Know your enemy") also worked better than "How X Does Y" titles.
4. **Long videos get nothing.** One 9 minute video a day, 0 to 4 views each.

## The plan (free tools only)
| # | Change | Why |
|---|---|---|
| 1 | Back to classic books only (public domain, Project Gutenberg) | Every top video is a classic book |
| 2 | Shorts 15 to 25 seconds: one bold line from the book, then why it matters today | Winners were 19 to 26 s, 60 to 70% watched |
| 3 | Open with the author and the boldest claim in the first 2 seconds | The Schopenhauer hook got 4 shares and 3 subs |
| 4 | Title is the quote or the claim, not "How X works" | Quote titles beat the new style |
| 5 | Pause the 9 minute videos | 0 to 4 views each |
| 6 | Favor philosophy, stoicism, strategy (Schopenhauer, Sun Tzu, Seneca, Marcus Aurelius) | Matches the hits and the #philosophy audience |

## How we will know it works
Check around Dec 23. Success: average watched above 60%, shares above zero, at least one Short above 500 views.

## Status
- Data pulled and saved: done.
- Built Dec 9 (shelfmade-whiteboard, the daily ShelfMade builder):
  - Changes 1 and 6: `WB_BOOKS=1`. `wb_auto.pick_book` picks a classic book from books.json not used in the last 30 videos; philosophy, stoicism and strategy authors 70% of the time.
  - Change 2: Shorts are 2 panels of 3 sentences (about 60 words). Length rule 18 to 38 s (was 40 to 59 s).
  - Change 3: the first sentence names the author and the book's boldest claim.
  - Change 4: title is "Author: the claim" with one emoji; the How/Why rule is off in book mode.
  - Share line in the post text: "Send this to someone who needs this line today."
  - Change 5: the daily 9 minute video is off. A manual run with only=long still builds one.
- Tests: tests/test_vidiq_plan_2026_12_09.py.
- Test build Dec 10 (run 48471651869, test only, not posted): two book Shorts, 28.5 s and 29.5 s. The cover shows the line big in the first second.
  Found: one title did not match its first line (Plato), and one line was wrongly put on Booker T. Washington ("bootstraps").
  Fixed: the topic now asks for a real, well-known idea from the book; the first sentence must state the same claim as the title;
  a second AI check corrects a title whose claim is not from that book; the reviewer now also fixes ideas put on the wrong author.

---

# Evidence: vidIQ numbers

## Where views come from (Sep 1 to Dec 10)
| Source | Views | Avg watched |
|---|---|---|
| Shorts feed | 3,134 (74%) | 42% |
| YouTube search | 540 | 49% |
| Channel page | 225 | 33% |

## Best videos
| Video | Length | Views | Avg watched | Shares |
|---|---|---|---|---|
| Studies In Pessimism (Schopenhauer) | 26 s | 415 | 60% | 4 |
| Know your enemy (Sun Tzu) | 23 s | 138 | 70% | 0 |
| The Art of War: 3 Lessons | 19 s | 106 | 63% | 0 |
| Turn over a new leaf (Arnold Bennett) | 31 s | 98 | 31% | 0 |
| Forage on the enemy (Sun Tzu) | 24 s | 87 | 63% | 0 |
Recent science Shorts (Dec): 0 to 73 views. Long videos (9 min): 0 to 4 views.

## Visual upgrade, Dec 10
- Found in test builds: Short panels now hold 3 items, so the 2-by-3 grid left the bottom third empty and icons looked small; a 1.4 s pause between panels; long captions ran off the screen.
- Built: Shorts with 3 items or fewer per panel use one big centred column (icons about 40% larger, clear of the caption band); the pause is 0.8 s in Shorts;
  captions shrink to fit. Test build 48480016611: "Seneca: Give Without Expecting Return", 24.5 s, the new column fills the screen. Test: tests/test_wb_vertical_layout.py.
