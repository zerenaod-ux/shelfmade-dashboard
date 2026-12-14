# Owner work log (all systems)
Owner rule (Dec 13, 2026, 10:27 PM CT): "make the system always update what we are doing and document everything."
Every change to ShelfMade, MindLore, Doodles, How It Ticks or Scanner V2 gets one dated line here (newest first), with the
detailed note in that system's own doc. How It Ticks lives in zerenaod-ux/content-engine; its lines are copied here too.

## 2026-12-13 (Sunday)
- 10:30 PM How It Ticks: owner skipped the seatbelt video (belt did not follow Tick, no real car interior, secret ball too
  small and looked like the wheel; "make it look exactly like the real world, in 3D, big objects first, then the micro
  things"). Started a Blender LOOK TEST (motion_modal/blender_look.py, workflow blender-look): real materials and light,
  the whole car cabin first, then the camera flies down to the retractor's steel ball. Nothing in the live systems changes.
- 10:04 PM How It Ticks: secret series, seatbelt video (x-ray sweep, Tick the robot), 40 s. Rated 6.5/10; owner skipped it.
- 9:56 PM How It Ticks: videos about 45-50 s; scripts reveal the hidden trick (content-engine short_format.py, director.py).
- 9:58 PM Doodles: blur check, only Leo and Mia in stories, judge rejects garbled lines (docs/DOODLES-MOTION-2026-12.md).
- 8:35 PM Doodles: clothes check, no clothes in the action prompt, first shot must move, no fast-mouth fallback, 40-60 s,
  six moving shots with different actions.
- 8:28 PM How It Ticks: full-screen worlds (THEME: sky, sea, grass) instead of the studio box.
- 5:12 PM all systems: first-second rule (the picture makes sense with the sound off).
- 5:05-9:20 PM How It Ticks: three new-style tests (canal lock, submarine, tower crane); owner approved submarine and crane.
- 4:27 PM MindLore: half of Shorts build on our own top Shorts, half stay new ideas.
- 3:40 PM MindLore: Buffer's 2 YouTube posts a day: a full day moves the post to the next free day.
- 2026-12-13 22:55 CT: Blender look test v1 (run 49212596434) rendered 5 s in 430 s on a Modal L4 (about $0.10). Smoother light and materials, but it failed: the camera started outside the door, flew into the red door sill, and the last second was black (camera inside the sill). The retractor was hidden behind the sill. Fix: camera now starts inside the cabin (rear seat view), the retractor sits on the pillar's inner face above the sill, plus a roof lamp and a small key light on the ball. Re-dispatched.
- 2026-12-13 22:50 CT: Scanner V2 (Mac): added the lead-time log (src/scanner/ignition/lead_log.py, data/lead-log/). It saves each stock's first heat-up time and the 35 minutes before each alarm. File only, alarms unchanged. Scanner restarted and confirmed waiting for market hours. Docs: ALARM_TIMING.md and CHANGELOG.
- 2026-12-14 02:25 CT: Blender look v2 (run 49214648455) works: starts inside the cabin, flies down the pillar into the retractor, ends sharp on the steel ball. Sent to Naod. Cabin still plain gray. Doodles run 49208819421 held, nothing published: the opening clip blurred twice (sharpness 0.06), then Kaggle stage 1 failed on the next story (outage mode, story given back). Fix: the remake had the same seed as the first try, so it failed the same way. Now each remake gets a new seed, there are up to 2 remakes, and the opening asks for a small, slow upper-body move.
- 2026-12-14 02:50 CT: How It Ticks 3D, first full film (owner yes, 40 to 60 s): seatbelt, 44.8 s, 133 words. New: tools/ht3d_voice.py (Kokoro af_heart, same channel voice), motion_modal/seatbelt_scene.py (Blender: full car cabin with seats, dash, wheel, screen, road and trees outside, a driver wearing the belt; the belt follows his body and the spool turns exactly with the belt; x-ray of the retractor: spool, spring, brass ratchet, lever, steel ball), motion_modal/seatbelt_film.py (8 L4 GPUs at once), tools/ht3d_mux.py (captions and hook title), workflow ht3d-seatbelt.yml. Checked 10 key frames locally before the GPU run.
- 2026-12-14 02:58 CT: First full 3D seatbelt film done (run 49247106501, release ht3d-seatbelt-49247106501): 44.8 s, 720x1280, voice and captions in sync. 8 L4 GPUs at once, about 53 GPU minutes in total (about $0.70 of free credit), 9.5 minutes from start to finish. My rating 7/10: a real car, the belt follows the driver, the mechanism is clear, and the brake lock reads well. Weak: the 'look inside' shot (5 to 8 s) is dark and cramped, the driver is a plain mannequin, and one caption frame overlapped (fixed in ht3d_mux.py). Sent to Naod for review, not published.
- 2026-12-14 03:02 CT: Owner: no subtitles on How It Ticks, the motion must grab people in the first 1 to 2 seconds. That was already the main engine's rule since Dec 11 (CE_SPEECH_CAPTIONS off) and my 3D tool broke it. Fixed: ht3d_mux.py adds no captions or title (HT3D_CAPTIONS=1 brings them back). The workflow now also keeps the clean film and voice, so a re-mix never needs a new render. Re-rendering the seatbelt film without captions.
