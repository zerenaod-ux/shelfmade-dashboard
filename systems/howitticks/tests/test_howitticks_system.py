import sys, json, datetime, unittest, tempfile
from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S))
import cards as C, rules as R, status as ST

NOW = '2026-12-19T23:00:00'          # 5:00 PM Chicago on Dec 19
UTC = datetime.timezone.utc


def make(queue=(), videos=(), review=(), buf=None, api=None, scripts=None):
    """A made-up pair of repos: returns (repo_root, ce_dir)."""
    d = Path(tempfile.mkdtemp()); root, ce = d / 'sd', d / 'ce'
    for p in ('data/scenes/review', 'publish'): (ce / p).mkdir(parents=True)
    (root / 'data/howitticks').mkdir(parents=True); (root / 'scripts/ht3d').mkdir(parents=True)
    (ce / 'data/scenes/ht3d-cpu-queue.json').write_text(json.dumps({'films': list(queue)}))
    (ce / 'data/scenes/videos.json').write_text(json.dumps(list(videos)))
    (ce / 'data/scenes/review/index.json').write_text(json.dumps({'items': [{'tag': t, 'folder': f} for t, f in review]}))
    (ce / 'publish/state.json').write_text(json.dumps(buf or {'done': {}}))
    (ce / 'posting-slots.json').write_text(json.dumps({'buffer_queue_limit': 6, 'slots': {'youtube': []}}))
    (root / 'data/howitticks/yt-api-state.json').write_text(json.dumps(api or {'done': {}}))
    for topic, n in (scripts or {}).items():
        (root / 'scripts/ht3d' / (topic + '.json')).write_text(json.dumps({'beats': [{'say': 'word ' * (n // 2)}, {'say': 'word ' * (n - n // 2)}]}))
    return root, ce


def vid(tag, **k): return dict({'tag': tag, 'title': 'Why ' + tag, 'topic_key': tag + '-3d'}, **k)
def card(tag, due, kind='short', voice='bella', public=False):
    return {'id': tag, 'title': tag, 'kind': kind, 'problems': [], 'build': {'queue': 'delivered', 'script_words': 150},
            'publish': {'youtube': {'booked': True, 'slot': due, 'public': public, 'parked': False, 'voice': voice},
                        'instagram': {'booked': False, 'public': False}, 'tiktok': {'booked': False, 'public': False}}}


class HowItTicksSystem(unittest.TestCase):
    def test_rules_file_reads(self):
        r = R.load()
        self.assertEqual((r['youtube_posts_per_day'], r['length_seconds_min'], r['length_seconds_max']), (2, 40, 60))
        self.assertEqual(r['youtube_slots_chicago'], ['12:30', '16:30'])
        self.assertEqual((r['voice'], r['loudness_target_lufs'], r['render_parallel_jobs_max']), ('en-US-AndrewNeural', -14, 12))
        self.assertEqual((r['script_words_min'], r['script_words_max'], r['brightness_stop_below'], r['brightness_target_new_films']), (140, 170, 50, 115))

    def test_one_card_per_film_joins_both_repos(self):
        root, ce = make(queue=[{'topic': 'pen', 'tag': 'f1', 'delivered': True, 'seconds': 46.9, 'brightness': 80}],
                        videos=[vid('f1', voice='andrew', seconds='45.1', source_release='ht3d-pen-rv-1'), vid('old2d', topic_key='rainbow')],
                        review=[('f1', 'saved')],
                        buf={'done': {'f1/instagram': {'remote': 'r', 'due': '2099-01-01T01:00:00.000Z'}, 'f1/tiktok': {'remote': 'r', 'due': '2000-01-01T00:00:00.000Z'}}},
                        api={'done': {'f1': {'video': 'v', 'due': '2099-01-01T18:30:00.000Z', 'voice': 'andrew'}}}, scripts={'pen': 150})
        c = C.build(root, ce, NOW); self.assertEqual(list(c), ['f1']); f = c['f1']; p = f['publish']
        self.assertEqual((f['voice'], f['no_post'], f['review']['decision'], f['build']['seconds'], f['build']['script_words']), ('andrew', False, 'approved', 45.1, 150))
        self.assertEqual((p['youtube']['booked'], p['youtube']['public'], p['youtube']['by'], p['youtube']['voice']), (True, False, 'youtube-api', 'andrew'))
        self.assertEqual((p['instagram']['booked'], p['instagram']['public'], p['tiktok']['public']), (True, False, True))
        self.assertEqual(f['problems'], [])

    def test_a_booking_not_in_andrew_is_a_problem(self):
        # 2026-12-21: Andrew is the target voice again (owner Dec 20). a: no voice mark. b: not Andrew but already public.
        # c: re-voiced in Bella, file on YouTube unknown. d: YouTube record says andrew (the Dec 21 swap) - no problem.
        api = {'done': {'a': {'video': 'v1', 'due': '2099-01-01T18:30:00.000Z'}, 'b': {'video': 'v2', 'due': '2000-01-01T18:30:00.000Z'},
                        'c': {'video': 'v3', 'due': '2099-01-02T18:30:00.000Z'}, 'd': {'video': 'v4', 'due': '2099-01-03T18:30:00.000Z', 'voice': 'andrew'}}}
        root, ce = make(videos=[vid('a'), vid('b'), vid('c', voice='bella', previous_video='x'), vid('d', voice='andrew', previous_video='x')],
                        review=[('a', 'saved'), ('b', 'saved'), ('c', 'saved'), ('d', 'saved')], api=api)
        c = C.build(root, ce, NOW)
        self.assertTrue(any('NOT in Andrew' in x for x in c['a']['problems'])); self.assertEqual(c['b']['problems'], [])
        self.assertEqual((c['c']['voice'], c['c']['publish']['youtube']['voice']), ('bella', 'unknown')); self.assertTrue(c['c']['problems'])
        self.assertEqual(c['d']['problems'], []); self.assertEqual(c['d']['publish']['youtube']['voice'], 'andrew')
        self.assertEqual(ST.report(c, R.load(), datetime.datetime(2026, 12, 19, 23, 0, tzinfo=UTC))['future_youtube_bookings_in_old_voice'], 2)

    def test_queue_problem_short_script_and_render_after_voice_change(self):
        q = [{'topic': 'top', 'tag': 'q1', 'problem': 'length 39.5 s is outside the allowed length'}, {'topic': 'lamp', 'tag': 'q2'},
             {'topic': 'tape', 'tag': 'q3', 'delivered': True, 'checked_release': 'ht3d-tape-50556903871'}]
        root, ce = make(queue=q, scripts={'top': 150, 'lamp': 102, 'tape': 100})
        c = C.build(root, ce, NOW)
        self.assertIn('render queue problem', c['q1']['problems'][0]); self.assertIn('102 spoken words', c['q2']['problems'][0])
        self.assertEqual((c['q3']['problems'], c['q3']['voice']), ([], 'bella'))      # delivered: its word count is history
        rep = ST.report(c, R.load(), datetime.datetime(2026, 12, 19, 23, 0, tzinfo=UTC))
        self.assertEqual((rep['films_waiting_for_a_render'], rep['films_stuck_with_a_problem']), (1, 1))

    def test_approved_without_booking_no_post_parked_and_double_slot(self):
        due = '2099-01-01T18:30:00.000Z'
        api = {'done': {'s1': {'video': 'v1', 'due': due, 'voice': 'andrew'}, 's2': {'video': 'v2', 'due': due, 'voice': 'andrew'}},
               'parked': {'pk@old': {'video': 'old', 'was_due': due, 'why': 'person part'}}}
        root, ce = make(videos=[vid('wait'), vid('test', no_post=True), vid('pk', no_post=True), vid('s1', voice='andrew'), vid('s2', voice='andrew')],
                        review=[(t, 'saved') for t in ('wait', 'test', 'pk', 's1', 's2')], api=api)
        c = C.build(root, ce, NOW)
        self.assertEqual(c['wait']['problems'], ['approved but has no YouTube booking'])
        self.assertEqual((c['test']['problems'], c['test']['no_post'], c['test']['publish']['youtube']['approved']), ([], True, False))
        self.assertEqual((c['pk']['publish']['youtube']['parked'], c['pk']['problems']), (True, []))
        self.assertTrue(all('two films in one YouTube slot' in c[t]['problems'][0] for t in ('s1', 's2')))

    def test_empty_to_park_list_does_not_crash(self):   # 2026-12-20: a hand edit wrote [] and the status job died (run 50670287723)
        root, ce = make(queue=[{'topic': 'pen', 'tag': 'f1', 'delivered': True}], videos=[vid('f1')], api={'done': {}, 'to_park': []})
        self.assertEqual(list(C.build(root, ce, NOW)), ['f1'])

    def test_status_red_only_for_today_or_tomorrow(self):
        now = datetime.datetime(2026, 12, 19, 23, 0, tzinfo=UTC)
        full = {t: card(t, d) for t, d in (('a', '2026-12-19T18:30:00.000Z'), ('b', '2026-12-19T22:30:00.000Z'), ('c', '2026-12-20T18:30:00.000Z'),
                                             ('d', '2026-12-20T22:30:00.000Z'), ('e', '2026-12-21T18:30:00.000Z'), ('f', '2026-12-21T22:30:00.000Z'),
                                             ('g', '2026-12-22T22:30:00.000Z'))}
        full['a']['publish']['youtube']['public'] = full['b']['publish']['youtube']['public'] = True
        full['long'] = card('long', '2026-12-20T16:00:00.000Z', kind='full')           # a full video never counts as a Short
        rep = ST.report(full, R.load(), now)
        self.assertTrue(rep['ok']); self.assertEqual(len(rep['days']), 4)
        self.assertEqual((rep['booked_through'], rep['days_booked_ahead'], rep['full_days_in_a_row_from_today']), ('2026-12-22', 3, 3))
        self.assertTrue(any('2026-12-22 has 1' in w for w in rep['warnings']))          # day 4 short: a warning, not red
        del full['d']; rep = ST.report(full, R.load(), now)
        self.assertFalse(rep['ok']); self.assertIn('2026-12-20 has 1', rep['rule_breaks'][0])

    def test_a_missing_record_stops_the_run(self):
        root, ce = make(); (ce / 'publish/state.json').unlink()
        with self.assertRaises(SystemExit): C.build(root, ce, NOW)


if __name__ == '__main__':
    unittest.main()
