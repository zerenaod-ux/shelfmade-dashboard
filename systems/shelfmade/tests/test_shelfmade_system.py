import sys, json, datetime, unittest, tempfile
from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S))
import cards as C, rules as R, status as ST

UTC = datetime.timezone.utc
NOW = datetime.datetime(2026, 12, 19, 23, 0, tzinfo=UTC)          # 5 PM Chicago on Dec 19
FAR = '2099-01-01T18:00:00.000Z'


def item(n, plat='youtube', title='T', style='creative'):
    d = {'id': 'gh%d-%s' % (n, plat), 'platform': plat, 'title': title, 'url': 'u'}
    if style: d['style'] = style
    return d


def card(n, due, style='creative', state='booked'):
    return {'id': n, 'system': 'shelfmade', 'title': n, 'style': style, 'problems': [],
            'publish': {'youtube': {'state': state, 'slot': due, 'by': 'youtube-api'}}}


class ShelfMadeSystem(unittest.TestCase):
    def root(self, approved, buf=None, backup=None, api=None):
        d = Path(tempfile.mkdtemp()); (d / 'publish').mkdir(); (d / 'data/shelfmade').mkdir(parents=True)
        (d / 'publish/approved.json').write_text(json.dumps({'items': approved}))
        (d / 'publish/state.json').write_text(json.dumps({'done': buf or {}, 'backup': backup or {}}))
        (d / 'data/shelfmade/yt-api-state.json').write_text(json.dumps(api or {'done': {}}))
        return d

    def test_rules_file_reads(self):
        r = R.load()
        self.assertEqual((r['length_seconds_min'], r['length_seconds_max'], r['posts_per_day']), (40, 60, 2))
        self.assertEqual(r['youtube_slots_chicago'], ['12:00', '21:00'])
        self.assertEqual((r['narrator_voice'], r['loudness_target_lufs'], r['new_style_only']), ('af_bella', -14, 'true'))

    def test_one_card_per_video_across_platforms(self):
        a = [item(1, p) for p in ('youtube', 'instagram', 'tiktok')]
        c = C.build(self.root(a, {'gh1-instagram': {'remote': 'r', 'due': FAR}},
                              api={'done': {'gh1-youtube': {'video': 'v', 'due': '2000-01-01T00:00:00.000Z'}}}), NOW)
        self.assertEqual(list(c), ['gh1']); p = c['gh1']['publish']
        self.assertEqual((p['youtube']['state'], p['youtube']['by'], p['instagram']['state'], p['instagram']['by'],
                          p['tiktok']['state']), ('public', 'youtube-api', 'booked', 'buffer', 'waiting'))
        self.assertEqual(c['gh1']['problems'], [])

    def test_style_old_when_no_mark(self):
        c = C.build(self.root([item(1), item(2, style=None)]), NOW)
        self.assertEqual((c['gh1']['style'], c['gh2']['style']), ('creative', 'old'))

    def test_parked_and_backup_lists(self):
        a = [item(1, style=None), item(2, style=None), item(3, style=None)]
        c = C.build(self.root(a, backup={'gh2-youtube': {'remote': 'r', 'due': FAR},
                                         'gh3-youtube': {'remote': 'r', 'due': FAR}},
                              api={'done': {'gh3-youtube': {'video': 'v', 'due': FAR}},
                                   'parked': {'gh1-youtube': {'video': 'x', 'was_due': FAR, 'why': 'old style'}}}), NOW)
        y = lambda k: c[k]['publish']['youtube']
        self.assertEqual((y('gh1')['state'], y('gh1')['by'], y('gh1')['why']), ('parked', 'youtube-api', 'old style'))
        self.assertEqual((y('gh2')['state'], y('gh2')['by']), ('parked', 'buffer'))
        self.assertEqual((y('gh3')['state'], y('gh3')['also_in']), ('booked', 'backup'))    # a live booking wins

    def test_double_booking_is_a_problem(self):
        c = C.build(self.root([item(2)], {'gh2-youtube': {'remote': 'b', 'due': FAR}},
                              api={'done': {'gh2-youtube': {'video': 'v', 'due': FAR}}}), NOW)
        self.assertIn('BOTH', c['gh2']['problems'][0])

    def test_two_videos_in_one_slot(self):
        c = C.build(self.root([item(1, title='A'), item(2, title='B'), item(3, title='C')],
                              {'gh1-youtube': {'remote': 'b', 'due': FAR}},
                              api={'done': {'gh2-youtube': {'video': 'v', 'due': '2099-01-01T18:00:00Z'},
                                            'gh3-youtube': {'video': 'w', 'due': '2099-01-02T18:00:00Z'}}}), NOW)
        self.assertIn('held by 2 videos', c['gh1']['problems'][0]); self.assertIn('held by 2', c['gh2']['problems'][0])
        self.assertEqual(c['gh3']['problems'], [])

    def test_same_title_twice_ignoring_emoji(self):
        a = [item(1, title='Nietzsche: God Is Dead \U0001F56F'), item(2, title='Nietzsche: God Is Dead \u2620'),
             item(3, title='Nietzsche: God Is Dead')]
        c = C.build(self.root(a, api={'done': {'gh1-youtube': {'video': 'v', 'due': '2099-01-01T18:00:00Z'},
                                               'gh2-youtube': {'video': 'w', 'due': '2099-01-04T18:00:00Z'},
                                               'gh3-youtube': {'video': 'p', 'due': '2000-01-01T18:00:00Z'}}}), NOW)
        self.assertIn('booked 2 times', c['gh1']['problems'][0]); self.assertTrue(c['gh2']['problems'])
        self.assertEqual(c['gh3']['problems'], [])                  # already public: history, not a future booking

    def full(self):
        return {k: card(k, d) for k, d in (('a', '2026-12-19T18:00:00Z'), ('b', '2026-12-20T03:00:00Z'),
                                           ('c', '2026-12-20T18:00:00Z'), ('d', '2026-12-21T03:00:00Z'))}

    def test_status_ok_and_later_days_only_warn(self):
        rep = ST.report(self.full(), R.load(), NOW)
        self.assertTrue(rep['ok']); self.assertEqual(len(rep['days']), 4); self.assertEqual(rep['full_days_ahead'], 1)
        self.assertEqual(len(rep['warnings']), 2); self.assertIn('2026-12-21 has 0', rep['warnings'][0])

    def test_status_breaks_when_tomorrow_is_short(self):
        cs = self.full(); del cs['d']; rep = ST.report(cs, R.load(), NOW)
        self.assertFalse(rep['ok']); self.assertIn('2026-12-20 has 1', rep['rule_breaks'][0])

    def test_status_breaks_on_old_style_in_future_and_counts_waiting(self):
        cs = self.full(); cs['c']['style'] = 'old'
        cs['w'] = card('w', None, state='waiting'); cs['x'] = card('x', None, style='old', state='waiting')
        rep = ST.report(cs, R.load(), NOW)
        self.assertFalse(rep['ok']); self.assertEqual(len(rep['old_style_booked_in_future']), 1)
        self.assertIn('new style only', rep['rule_breaks'][0])
        self.assertEqual((rep['approved_new_style_waiting'], rep['approved_old_style_not_booked']), (['w'], ['x']))

    def test_card_problem_makes_status_red(self):
        cs = self.full(); cs['a']['problems'] = ['gh1-youtube is booked by BOTH Buffer and the YouTube API']
        self.assertFalse(ST.report(cs, R.load(), NOW)['ok'])


if __name__ == '__main__':
    unittest.main()
