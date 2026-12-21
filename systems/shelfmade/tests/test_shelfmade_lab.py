"""Tests of the ShelfMade Opening Lab and First Viewer helpers (no network)."""
import sys, unittest, tempfile
from pathlib import Path
S = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(S), str(S / 'stations' / 'script'), str(S / 'stations' / 'check')]
import opening_lab as OL, first_viewer as FV


def script():
    return {'title': 'Plato: Love Is Divine Madness', 'panels': [{'sentences': [
        {'say': 'Plato said love is a kind of divine madness.', 'item': {'kind': 'icon', 'anchor': 'madness'}}, {'say': 'It pulls you past reason.'}]}]}


class Lab(unittest.TestCase):
    def test_author(self):
        self.assertEqual(OL.author_of('Plato: Love Is Divine Madness'), 'plato')
        self.assertEqual(OL.author_of('No author here'), '')

    def test_best_is_used_and_anchor_follows(self):
        def ask(s, p):
            if 'openings' in p: return {'openings': ['Why did Plato call your crush a gift from the gods?', 'Love is boring.']}
            return {'scores': [4, 9]}
        s = OL.apply(script(), ask)
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Why did Plato call your crush a gift from the gods?')
        self.assertIn(s['panels'][0]['sentences'][0]['item']['anchor'].lower(), s['panels'][0]['sentences'][0]['say'].lower())
        self.assertEqual(len(s['opening_lab']['candidates']), 2)          # the one without the author was thrown away

    def test_failure_keeps_the_writers_sentence(self):
        s = OL.apply(script(), lambda a, b: 1 / 0)
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Plato said love is a kind of divine madness.')
        self.assertEqual(s['opening_lab']['by'], 'local only')

    def test_invented_quote_is_blocked(self):
        sc = {'title': 'Franklin: Stop Wasting Your Hour', 'panels': [{'sentences': [{'say': 'Franklin said lost time is never found again.'}]}]}
        self.assertTrue(OL.invented('Franklin says stop blaming the traffic light.', sc))
        self.assertTrue(OL.invented('Franklin said "guard your phone like gold".', sc))
        self.assertFalse(OL.invented('Franklin dares you to guard one hour today.', sc))
        self.assertFalse(OL.invented('Why did Franklin call lost time the only real debt?', sc))
        def ask(s, p):
            if 'openings' in p: return {'openings': ['Franklin says stop blaming the traffic light.', 'Franklin dares you to guard one hour today.', 'Franklin begged his son to burn the clock.']}
            if 'invented' in p: return {'invented': [False, False, False, True]}   # writer's own + 3 lab sentences; the fact judge sees the last one (the local check took the traffic light)
            return {'scores': [3, 9]}
        s = OL.apply(sc, ask); r = s['opening_lab']
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Franklin dares you to guard one hour today.')
        self.assertEqual([b['line'] for b in r['blocked']], ['Franklin says stop blaming the traffic light.', 'Franklin begged his son to burn the clock.'])
        self.assertEqual(len(r['candidates']), 2)

    def test_writers_own_sentence_is_never_thrown_away(self):
        sc = {'title': 'Franklin: Stop Wasting Your Hour', 'panels': [{'sentences': [{'say': 'Franklin says your phone eats your hour.'}]}]}
        s = OL.apply(sc, None)
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Franklin says your phone eats your hour.')
        self.assertTrue(any('flagged and kept' in n for n in s['opening_lab']['notes']))

    def test_title_read_aloud_scores_low(self):
        sc = script()
        self.assertLess(OL.local_score('Plato says: Love Is Divine Madness \U0001F496', sc), OL.local_score('Why did Plato call your love a madness?', sc))


    def test_patterns(self):
        sc = script()
        self.assertEqual(OL.pattern('I dare you to love like Plato did.', sc), 'dare')
        self.assertEqual(OL.pattern('Plato dares you to fall in love.', sc), 'dare')
        self.assertEqual(OL.pattern('Why did Plato call love madness?', sc), 'question')
        self.assertEqual(OL.pattern('Stop calling love a choice, Plato says.', sc), 'command')
        self.assertEqual(OL.pattern('Plato said love is a kind of divine madness.', sc), 'author-says')
        self.assertEqual(OL.pattern('Plato shows love is a kind of divine madness.', sc), 'author-says')   # 2026-12-20: 'Bennett shows' slipped through
        self.assertEqual(OL.pattern('Plato argues that love is madness.', sc), 'author-says')

    def test_variety_skips_a_recent_pattern(self):
        # 2026-12-20: the picks kept starting "I dare you". A dare that scores best is NOT picked when a dare was used lately.
        def ask(s, p):
            if 'openings' in p:
                self.assertIn('dare', p)                                       # the writer is told what to avoid
                return {'openings': ['I dare you to love like Plato did.', 'Why did Plato call your crush madness?']}
            if 'invented' in p: return {'invented': [False, False, False]}
            return {'scores': [3, 10, 7]}
        s = OL.apply(script(), ask, recent=['dare', 'author-says'])
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Why did Plato call your crush madness?')
        self.assertEqual(s['opening_lab']['pattern'], 'question')

    def test_variety_never_stops_a_build(self):
        every = ['author-says', 'question', 'most-people', 'command', 'you-think', 'here is']
        s = OL.apply(script(), None, recent=every)                           # writer's line and every fallback repeat: writer's line used
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Plato said love is a kind of divine madness.')
        self.assertTrue(any('repeats a recent' in n for n in s['opening_lab']['notes']))

    def test_fallback_gives_variety_without_any_model(self):
        # 2026-12-20: build 50671311594, no model answered, the writer's repeat was kept. Now a fixed rewrite is used.
        s = OL.apply(script(), None, recent=['author-says'])
        rec = s['opening_lab']; said = s['panels'][0]['sentences'][0]['say']
        self.assertNotEqual(rec['pattern'], 'author-says')
        self.assertIn('Plato', said)
        self.assertEqual(OL.invented(said, script()), '')
        self.assertTrue(any(c['from'] == 'fallback' for c in rec['candidates']))
        self.assertTrue(any('fallback' in n for n in rec['notes']))

    def test_fallback_when_the_models_fail(self):
        def ask(system, prompt): raise RuntimeError('quota')
        s = OL.apply(script(), ask, recent=['author-says', 'question'])
        self.assertNotIn(s['opening_lab']['pattern'], ('author-says', 'question'))

    def test_history_round_trip(self):
        hist = [{'topic': 'a', 'opening_pattern': 'dare'}, {'topic': 'b'}, {'topic': 'x'}]
        sc = dict(script(), topic='x'); rec = OL.run(sc, None)[1]
        self.assertTrue(OL.remember(hist, sc, rec))
        self.assertEqual(OL.recent_patterns(hist), ['dare', 'author-says'])
        self.assertEqual(OL.recent_patterns(hist * 10, 8), (['dare', 'author-says'] * 10)[-8:])


class Viewer(unittest.TestCase):
    def test_read_post(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'POST_THIS.txt'; f.write_text('Plato: Love Is Divine Madness\n\nPlato said love is madness. It pulls you.\n\nSend this.\n')
            self.assertEqual(FV.read_post(f), ('Plato: Love Is Divine Madness', 'Plato said love is madness. It pulls you.'))

    def test_verdict(self):
        self.assertTrue(FV.verdict({'score': 8}, {'first_viewer_min_score': 7})['passed'])
        self.assertIsNone(FV.verdict({'skipped': 'x'}, {})['passed'])


if __name__ == '__main__':
    unittest.main()


def test_fallback_keeps_two_word_author():
    import opening_lab as _o
    assert _o.fallbacks({'title': 'Lao Tzu: Quiet Power Wins 🌊'})[0].startswith('Why did Lao Tzu believe')


def _script(title, first):
    return {'title': title, 'panels': [{'sentences': [{'say': first, 'item': {'kind': 'icon', 'anchor': 'x'}}, {'say': 'More.'}]}]}


def test_sibling_shorts_never_share_a_fallback_family():
    # 2026-12-21: run of 00:37 UTC built short1 (Lubbock) and short2 (Aristotle) side by side, no model answered, and both
    # opened "Most people miss what ... saw". Same recent list as that day; short2 now takes a different family.
    recent = ['dare', 'dare', 'author-says', 'dare', 'you-think', 'question']
    a = OL.apply(_script('Lubbock: You Are Misunderstanding the Power of Rest', 'Sir John Lubbock says rest is power.'), None, recent=recent, slot=0)
    b = OL.apply(_script('Aristotle: Why You Need Other People', 'Aristotle says people need people.'), None, recent=recent, slot=1)
    pa, pb = a['opening_lab']['pattern'], b['opening_lab']['pattern']
    assert pa != pb, (pa, pb)
    assert pa not in recent and pb not in recent
    assert any('sibling slot 1' in n for n in b['opening_lab']['notes'])


def test_slot_zero_is_unchanged():
    # short1 keeps the plain best pick (no behaviour change for a single Short)
    recent = ['author-says']
    a = OL.apply(_script('Plato: Love Is Divine Madness', 'Plato said love is a kind of divine madness.'), None, recent=recent)
    b = OL.apply(_script('Plato: Love Is Divine Madness', 'Plato said love is a kind of divine madness.'), None, recent=recent, slot=0)
    assert a['opening_lab']['picked'] == b['opening_lab']['picked']


def test_slots_from_job_names():
    assert (OL.SLOTS['short1'], OL.SLOTS['short2'], OL.SLOTS['second'], OL.SLOTS['series']) == (0, 1, 2, 3)
