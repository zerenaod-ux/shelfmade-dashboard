"""Opening Lab and topic mix: the rules they must keep, tested with a stand-in writer (no network)."""
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'systems/mindlore/stations/script')); sys.path.insert(0, str(ROOT))
import opening_lab


def script():
    return {'public_title': 'Why Half Missed the Gorilla', 'hook': 'You think you would notice a gorilla.',
            'narration': 'You think you would notice a gorilla. Half of the people did not. That is why you miss things.'}


def writer(best):
    def call(prompt):
        if '"openings"' in prompt:
            return {'openings': [{'type': 'moment', 'text': 'You count passes and a gorilla walks by.'}, {'type': 'question', 'text': 'What would you miss while counting?'},
                                 {'type': 'mistake', 'text': 'You believe your eyes see everything.'}, {'type': 'surprise', 'text': '50 percent of you miss a gorilla.'},
                                 {'type': 'payoff', 'text': 'Your eyes only see what you look for.'}]}
        return {'scores': [{'n': i + 1, 'score': (9 if i == best else 5), 'why': 'x'} for i in range(6)]}
    return call


class Lab(unittest.TestCase):
    def test_better_opening_replaces_the_written_one(self):
        d = script(); rec = opening_lab.run(d, writer(4), lambda x: [])
        self.assertTrue(rec['changed']); self.assertEqual(rec['type'], 'surprise')
        self.assertTrue(d['narration'].startswith('50 percent of you miss a gorilla. Half of the people'))
        self.assertEqual(d['hook'], '50 percent of you miss a gorilla.')

    def test_written_opening_stays_when_it_scores_best(self):
        d = script(); rec = opening_lab.run(d, writer(0), lambda x: [])
        self.assertFalse(rec['changed']); self.assertEqual(d['hook'], 'You think you would notice a gorilla.'); self.assertEqual(rec['type'], 'mistake')

    def test_an_opening_that_breaks_a_rule_is_never_used(self):
        d = script(); rec = opening_lab.run(d, writer(2), lambda x: ['rule broken'] if x['hook'].startswith('What') else [])
        self.assertFalse(rec['changed']); self.assertEqual(d['hook'], 'You think you would notice a gorilla.')

    def test_a_failing_writer_never_blocks(self):
        def boom(p): raise RuntimeError('no network')
        d = script(); rec = opening_lab.run(d, boom, lambda x: [])
        self.assertFalse(rec['changed']); self.assertIn('skipped', rec['note'])


class Mix(unittest.TestCase):
    def test_lanes_rotate_and_two_of_six_stay_you(self):
        import story_short as S
        h = {'items': []}; seen = []
        for _ in range(6):
            lane, theme = S.mix_lane(h); seen.append(lane); h['items'].append({'lane': lane, 'theme': theme, 'title': ''})
        self.assertEqual(seen, S.LANE_ORDER); self.assertEqual(seen.count('you_body'), 2)

    def test_ending_may_not_repeat_the_opening(self):
        import story_short as S
        self.assertTrue(S._ending_bad({'hook': 'You think lunch makes you lazy.', 'narration': 'You think lunch makes you lazy. No. Remember, you think lunch makes you lazy.'}))
        self.assertFalse(S._ending_bad({'hook': 'You think lunch makes you lazy.', 'narration': 'You think lunch makes you lazy. No. Lunch slows your body clock, not your will.'}))


if __name__ == '__main__':
    unittest.main()
