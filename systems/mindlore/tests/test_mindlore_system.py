import sys, json, datetime, unittest, tempfile
from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S))
import cards as C, rules as R, status as ST

FAR = '2099-01-01T23:00:00.000Z'; FAR2 = '2099-01-02T03:00:00.000Z'; OLD = '2000-01-01T23:00:00.000Z'


def item(vid, plat='youtube', title='Why You Blink', style=None):
    i = {'id': '%s-ml-%s' % (vid, plat), 'platform': plat, 'title': title, 'url': 'u'}
    if style: i['style'] = style
    return i


class MindLoreSystem(unittest.TestCase):
    def root(self, approved, buf=None, api=None, titles=None, backup=None):
        d = Path(tempfile.mkdtemp()); (d / 'publish').mkdir(); (d / 'data/mindlore').mkdir(parents=True)
        (d / 'publish/approved-mindlore.json').write_text(json.dumps({'items': approved}))
        (d / 'publish/state-mindlore.json').write_text(json.dumps({'done': buf or {}, 'backup': backup or {}}))
        (d / 'data/mindlore/yt-api-state.json').write_text(json.dumps(api or {'done': {}}))
        (d / 'data/mindlore/creative-titles.json').write_text(json.dumps(titles or []))
        return d

    def test_rules_file_reads(self):
        r = R.load()
        self.assertEqual((r['posts_per_day'], r['stock_target'], r['new_style_only'], r['auto_approve_shorts']), (2, 12, 'true', 'true'))
        self.assertEqual(r['youtube_slots_chicago'], ['17:00', '21:00'])

    def test_one_card_per_video_across_platforms(self):
        a = [item('gh1', p) for p in ('youtube', 'instagram', 'tiktok')]
        c = C.build(self.root(a, {'gh1-ml-instagram': {'remote': 'r', 'due': FAR}},
                              {'done': {'gh1-ml-youtube': {'video': 'v', 'due': OLD}}}))
        self.assertEqual(list(c), ['gh1']); p = c['gh1']['publish']
        self.assertEqual((p['youtube']['state'], p['youtube']['by'], p['instagram']['state'], p['instagram']['by'], p['tiktok']['state']),
                         ('public', 'youtube-api', 'booked', 'buffer', 'waiting'))
        self.assertEqual(p['instagram']['slot_chicago'], '2099-01-01 17:00')

    def test_style_from_mark_or_title_list(self):
        a = [item('gh1', style='creative'), item('gh2', title='Why Listed'), item('gh3', title='Not Listed')]
        c = C.build(self.root(a, titles=['Why Listed']))
        self.assertEqual([c[k]['style'] for k in ('gh1', 'gh2', 'gh3')], ['creative', 'creative', 'old'])

    def test_parked_and_backup(self):
        a = [item('gh5'), item('gh5', 'instagram')]
        c = C.build(self.root(a, api={'done': {}, 'parked': {'gh5-ml-youtube': {'video': 'v', 'was_due': FAR, 'why': 'old style'}}},
                              backup={'gh5-ml-instagram': {'remote': 'r', 'due': FAR}}))
        p = c['gh5']['publish']
        self.assertEqual((p['youtube']['state'], p['youtube']['why'], p['youtube']['was_slot']), ('parked', 'old style', FAR))
        self.assertNotIn('slot', p['youtube'])
        self.assertEqual((p['instagram']['state'], p['instagram'].get('backup')), ('waiting', True))

    def test_booked_by_both_paths_is_a_problem(self):
        a = [item('gh2')]
        c = C.build(self.root(a, {'gh2-ml-youtube': {'remote': 'b', 'due': FAR}}, {'done': {'gh2-ml-youtube': {'video': 'v', 'due': FAR}}}))
        self.assertIn('BOTH', c['gh2']['problems'][0])
        c = C.build(self.root(a, {'gh2-ml-youtube': {'remote': 'b', 'due': OLD}}, {'done': {'gh2-ml-youtube': {'video': 'v', 'due': OLD}}}))
        self.assertEqual(c['gh2']['problems'], []); self.assertIn('BOTH', c['gh2']['history'][0])     # past: kept as history

    def test_two_videos_in_one_slot_is_a_problem(self):
        a = [item('gh3', title='A'), item('gh4', title='B'), item('gh6', title='C')]
        c = C.build(self.root(a, {'gh3-ml-youtube': {'remote': 'b', 'due': FAR}, 'gh6-ml-youtube': {'remote': 'c', 'due': FAR2}},
                              {'done': {'gh4-ml-youtube': {'video': 'v', 'due': FAR}}}))
        self.assertIn('holds 2 videos', c['gh3']['problems'][0]); self.assertIn('gh3, gh4', c['gh4']['problems'][0])
        self.assertEqual(c['gh6']['problems'], [])

    def test_same_title_booked_twice_in_the_future(self):
        a = [item('gh7', title='Why Same'), item('gh8', title='Why Same'), item('gh9', title='Why Same')]
        c = C.build(self.root(a, {'gh7-ml-youtube': {'remote': 'b', 'due': FAR}, 'gh9-ml-youtube': {'remote': 'x', 'due': OLD}},
                              {'done': {'gh8-ml-youtube': {'video': 'v', 'due': FAR2}}}))
        self.assertIn('same title', c['gh7']['problems'][0]); self.assertIn('same title', c['gh8']['problems'][0])
        self.assertEqual(c['gh9']['problems'], [])                 # already public: not a future booking

    def mk(self, n, due, style='creative', state='booked'):
        return {'id': n, 'system': 'mindlore', 'title': n, 'style': style, 'problems': [], 'history': [],
                'publish': {'youtube': {'state': state, 'slot': due, 'by': 'youtube-api'}}}

    NOW = datetime.datetime(2026, 12, 20, 4, 0, tzinfo=datetime.timezone.utc)      # 2026-12-19 10:00 PM Chicago
    DUES = (('a', '2026-12-19T23:00:00Z', 'public'), ('b', '2026-12-20T03:00:00Z', 'public'),
            ('c', '2026-12-20T23:00:00Z', 'booked'), ('d', '2026-12-21T03:00:00Z', 'booked'))

    def full(self):
        return {k: self.mk(k, d, state=s) for k, d, s in self.DUES}

    def test_status_ok_then_breaks_when_a_day_is_short(self):
        cards = self.full(); cards['w'] = {'id': 'w', 'title': 'w', 'style': 'creative', 'problems': [], 'publish': {'youtube': {'state': 'waiting'}}}
        rep = ST.report(cards, R.load(), self.NOW)
        self.assertTrue(rep['ok']); self.assertEqual((rep['approved_waiting_for_a_slot'], rep['stock'], rep['days_ahead'], rep['full_days_in_a_row_from_tomorrow']), (1, 3, 1, 1))
        del cards['d']; rep = ST.report(cards, R.load(), self.NOW)
        self.assertFalse(rep['ok']); self.assertIn('2026-12-20 has 1', rep['rule_breaks'][0])

    def test_status_breaks_on_old_style_booked_in_the_future(self):
        cards = self.full(); cards['d']['style'] = 'old'; rep = ST.report(cards, R.load(), self.NOW)
        self.assertFalse(rep['ok']); self.assertEqual(len(rep['old_style_booked_in_future']), 1)
        cards = self.full(); cards['a']['style'] = 'old'                    # an old-style video already public is history, not a break
        self.assertTrue(ST.report(cards, R.load(), self.NOW)['ok'])

    def test_status_breaks_on_a_time_outside_the_slots(self):
        cards = self.full(); cards['e'] = self.mk('e', '2026-12-21T18:00:00Z'); rep = ST.report(cards, R.load(), self.NOW)
        self.assertFalse(rep['ok']); self.assertIn('2026-12-21 12:00', rep['rule_breaks'][0])

    def test_status_carries_card_problems(self):
        cards = self.full(); cards['c']['problems'] = ['x is booked by BOTH Buffer and the YouTube API']
        rep = ST.report(cards, R.load(), self.NOW); self.assertFalse(rep['ok']); self.assertIn('BOTH', rep['rule_breaks'][0])


if __name__ == '__main__':
    unittest.main()
