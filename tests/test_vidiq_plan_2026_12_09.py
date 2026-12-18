"""Checks for the Dec 9, 2026 vidIQ plan (docs/vidiq/*-2026-12-09.md): shorter Shorts, ShelfMade back to classic books,
long videos paused, MindLore belief-flip hooks, search-style titles and a send line."""
import json, os, re, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class ShelfMadeBooks(unittest.TestCase):
    def test_book_mode_picks_a_classic_book_and_records_it(self):
        import wb_auto
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {'WB_BOOKS': '1'}), mock.patch.object(wb_auto, 'HIST', Path(d) / 'h.json'):
            t = wb_auto.pick(llm=object())   # no AI call in book mode
            h = json.loads((Path(d) / 'h.json').read_text())
        self.assertIn('classic book', t)
        self.assertEqual(h[-1]['cat'], 'classic books')
        self.assertTrue(h[-1]['book'])

    def test_book_mode_skips_books_used_recently(self):
        import wb_auto
        books = [{'title': 'A', 'author': 'Seneca'}, {'title': 'B', 'author': 'Seneca'}]
        for _ in range(20):
            self.assertEqual(wb_auto.pick_book([{'book': 'A'}], books)['title'], 'B')

    def test_short_rule_is_18_to_38_seconds(self):
        import wb_build
        self.assertEqual((wb_build.RULES['short']['min'], wb_build.RULES['short']['max']), (18.0, 38.0))

    def test_book_titles_keep_the_quote_and_plain_titles_keep_how_why(self):
        import wb_build
        with mock.patch.dict(os.environ, {'WB_BOOKS': '1'}):
            self.assertTrue(wb_build.fix_title('Sun Tzu: Know Your Enemy ⚔').startswith('Sun Tzu'))
        with mock.patch.dict(os.environ, {'WB_BOOKS': '0'}):
            self.assertTrue(wb_build.fix_title('Ants Build Bridges').startswith('Why'))

    def test_book_short_post_has_a_send_line(self):
        import wb_build
        script = {'title': 'Seneca: Time Is Your Only Wealth ⏳', 'topic': 't', 'panels': [{'title': 'x', 'sentences': [{'say': 'Seneca said time is the only thing you own.'}, {'say': 'You spend it like it is free.'}]}]}
        with mock.patch.dict(os.environ, {'WB_BOOKS': '1'}):
            txt = wb_build.post_text(script, {'panels': []}, 'short')
        self.assertIn('Send this to someone', txt)

    def test_short_prompt_asks_for_two_panels_and_an_author_hook(self):
        import wb_writer
        seen = {}
        class L:
            def json_call(self, system, p, **k):
                seen['p'] = p
                return {'panels': []}
        out = {'chapters': [{'title': 'c', 'job': 'j', 'analogy': 'a'}], 'symbol': 's'}
        with mock.patch.dict(os.environ, {'WB_BOOKS': '1'}), self.assertRaises(ValueError):
            wb_writer.write_chapter('topic', out, 0, L(), short=True)
        self.assertIn('exactly 2 panels', seen['p'])
        self.assertIn('names the author', seen['p'])

    def test_outline_prompt_formats_with_book_title_rule(self):
        import wb_writer
        seen = {}
        class L:
            def json_call(self, system, p, **k):
                seen['p'] = p
                return {'chapters': [{'title': 'x'}]}
        with mock.patch.dict(os.environ, {'WB_BOOKS': '1'}):
            wb_writer.outline('topic', 1, L())
        self.assertIn('author surname and a colon', seen['p'])
        self.assertIn('never invent a quote', seen['p'])

    def test_wrong_book_title_is_corrected(self):
        import wb_writer
        class L:
            def json_call(self, system, p, **k):
                return {'ok': False, 'title': 'Washington: Work With Your Hands 🛠'}
        self.assertEqual(wb_writer.check_book_title('Up From Slavery', 'Washington: Lift Your Bootstraps 🥾', L()), 'Washington: Work With Your Hands 🛠')

    def test_title_check_failure_keeps_original(self):
        import wb_writer
        class L:
            def json_call(self, *a, **k):
                raise RuntimeError('quota')
        self.assertEqual(wb_writer.check_book_title('t', 'Seneca: Time Is Wealth ⏳', L()), 'Seneca: Time Is Wealth ⏳')


class LongVideosPaused(unittest.TestCase):
    def test_whiteboard_long_runs_only_when_asked_by_hand(self):
        wf = (ROOT / '.github/workflows/shelfmade-whiteboard.yml').read_text()
        self.assertIn('if [ "$J" = "long" ] && [ "$O" != "long" ]', wf)
        self.assertIn("WB_BOOKS: '1'", wf)

    def test_mindlore_2d_has_no_schedule_and_is_not_kicked(self):
        wf = (ROOT / '.github/workflows/mindlore-2d.yml').read_text()
        self.assertFalse(re.search(r'^\s+- cron:', wf, re.M))
        self.assertNotIn("'mindlore-2d.yml'", (ROOT / 'kick.py').read_text())
        self.assertNotIn("'mindlore-2d.yml'", (ROOT / 'watchdog.py').read_text())


class MindLoreShorts(unittest.TestCase):
    def _draft(self, words, title='Why Songs Get Stuck In Your Head 🎶'):
        return {'public_title': title, 'hook': 'You think songs stick because you like them.', 'thumb': 'STUCK SONG',
                'send_line': 'Send this to the friend who hums all day.', 'narration': words,
                'claims': [{'claim': 'c', 'who': 'Ira Hyman', 'year': '2013', 'place': 'Western Washington University'},
                           {'claim': 'c', 'who': 'Kelly Jakubowski', 'year': '2016', 'place': 'Durham University'}]}

    def test_micro_check_passes_a_good_micro_short(self):
        import story_rules
        nar = ('You think songs stick because you like them. In 2013, Ira Hyman found unfinished songs stick more. '
               'About 90 percent of people get earworms every week. Finish the song, and you stop thinking it.')
        self.assertEqual(story_rules.check_micro(self._draft(nar)), [])

    def test_micro_check_rejects_missing_year_and_source(self):
        import story_rules
        bad = story_rules.check_micro(self._draft('You think songs stick. They do. Nobody knows why. Really.'))
        self.assertTrue(any('year' in b for b in bad))

    def test_journalist_source_and_year_mismatch_are_rejected(self):
        import story_rules
        d = self._draft('You think boredom kills focus. Jonah Lehrer reports 1990s research found 20 minutes helped. Your idle time is a gift.')
        d['claims'] = [{'claim': 'c', 'who': 'Jonah Lehrer', 'year': '2012', 'place': 'The New Yorker'}, {'claim': 'c', 'who': 'University of East Anglia', 'year': '2014', 'place': 'UK'}]
        bad = story_rules.check_micro(d)
        self.assertTrue(any('journalist' in b for b in bad))
        self.assertTrue(any('year said' in b for b in bad))

    def test_writer_prompt_has_belief_flip_search_title_and_send_line(self):
        import story_short
        seen = {}
        def call(p):
            seen['p'] = p
            raise RuntimeError('stop')
        with tempfile.TemporaryDirectory() as d, mock.patch.object(story_short, 'HIST', Path(d) / 'h.json'), mock.patch.object(story_short, 'OUT', Path(d) / 'o'), mock.patch.object(story_short, 'pick_theme', lambda h: 'memory'):
            self.assertIsNone(story_short.one(call))
        self.assertIn('You think', seen['p'])
        self.assertIn('type into YouTube search', seen['p'])
        self.assertIn('send_line', seen['p'])
        self.assertNotIn('150-190 words', seen['p'])


class DoodlesShorts(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / 'doodles_engine'))

    def test_short_length_is_40_to_60_seconds_and_95_to_115_words(self):
        """2026-12-18: THIS TEST USED TO ASSERT 22-40 s AND 60-72 WORDS. That decision is reversed.

        It came from a Dec 9 vidIQ note that 66-second Shorts kept only 18-27% of viewers. That figure is
        RETENTION PERCENT, not views. Read off the live channel on Dec 18: every video past 200 views is about
        66 s (277, 267, 236), and every Short since the Dec 11 switch to 22-40 s got under 10 views. The short
        format kept a higher percentage of a vanished audience. Owner's call: 40-60 s for both story kinds.
        The old assertion is kept in this docstring on purpose, so the reversal is on the record.
        """
        import dialogue_quality as q
        self.assertEqual((q.MIN_SECONDS, q.MAX_SECONDS, q.MIN_WORDS, q.MAX_WORDS), (40.0, 60.0, 95, 115))
        self.assertEqual(q.POLICY, 'full-length-v1')

    def test_writer_asks_for_feeling_hook_feeling_title_and_sendable_end(self):
        src = (ROOT / 'doodles_engine/story_writer.py').read_text()
        self.assertIn('40–60-second', src)   # 2026-12-13 owner
        self.assertIn('in the first 2 seconds', src)
        self.assertIn('name the everyday FEELING plainly', src)
        self.assertIn('send to a friend', src)
        self.assertIn('def pick_feeling', src)

    def test_long_doodles_paused(self):
        wf = (ROOT / '.github/workflows/doodles-full.yml').read_text()
        self.assertFalse(re.search(r'^\s+- cron:', wf, re.M))
        self.assertNotIn("'doodles-full.yml'", (ROOT / 'kick.py').read_text())


if __name__ == '__main__':
    unittest.main()
