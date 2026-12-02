import unittest

from publisher import fair_daily_plan


class FairDailyPlanTests(unittest.TestCase):
    def test_daily_cap_is_shared_by_earliest_due_time(self):
        plan = [
            ("youtube", {"id": "yt-1"}, "2026-12-01T18:00:00.000Z"),
            ("youtube", {"id": "yt-2"}, "2026-12-01T21:00:00.000Z"),
            ("instagram", {"id": "ig-1"}, "2026-12-01T18:00:00.000Z"),
            ("instagram", {"id": "ig-2"}, "2026-12-01T20:00:00.000Z"),
            ("tiktok", {"id": "tt-1"}, "2026-12-01T20:00:00.000Z"),
            ("tiktok", {"id": "tt-2"}, "2026-12-01T21:30:00.000Z"),
        ]

        selected = fair_daily_plan(plan, 6)

        self.assertEqual(len(selected), 6)
        self.assertEqual(
            {network for network, _, _ in selected},
            {"youtube", "instagram", "tiktok"},
        )
        self.assertEqual(
            [due for _, _, due in selected],
            sorted(due for _, _, due in selected),
        )

    def test_cap_does_not_exceed_room_or_go_negative(self):
        plan = [
            ("tiktok", {"id": "tt-1"}, "2026-12-01T20:00:00.000Z"),
            ("youtube", {"id": "yt-1"}, "2026-12-01T18:00:00.000Z"),
        ]

        self.assertEqual(len(fair_daily_plan(plan, 1)), 1)
        self.assertEqual(fair_daily_plan(plan, 0), [])
        self.assertEqual(fair_daily_plan(plan, -1), [])


if __name__ == "__main__":
    unittest.main()
