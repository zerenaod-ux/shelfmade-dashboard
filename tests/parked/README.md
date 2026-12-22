# Parked tests

Tests kept for the record, not run. Nothing is deleted. Each line says why it was parked and what replaced it.

- `eyes_blink_both_2026-11-26.py` (was `tests/test_eyes_blink_both.py`), parked 2026-12-21 about 10:20 PM CT.
  It checks the rule of 2026-11-26: when one eye cannot be measured, copy the other eye's mask so both blink.
  On 2026-12-09 that rule was REVERSED on purpose ("Doodles: stable eyes, clean blinks"): if either eye is
  unreadable, neither eye is touched. `doodles_engine/eyes.py` no longer has `_eye_mask`, so this test could
  only error. The rule in force is tested by `tests/test_doodles_eyes.py`
  (`test_if_one_eye_cannot_be_read_neither_is_touched`), which CI runs.
  To bring the old rule back: restore the Nov 26 eye code first, then move this file back to `tests/`.
