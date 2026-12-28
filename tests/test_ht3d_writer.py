"""2026-12-27: the How It Ticks writer (systems/howitticks/stations/script/writer.py). The AI is replaced by canned
answers: the point is that nothing it answers is trusted, problems go back to it, and a film that keeps failing is not made."""
import copy, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'systems', 'howitticks', 'stations', 'script'))
import writer as W  # noqa: E402

ROW = {'topic': 'test_switch', 'machine': 'a light switch', 'fact': 'an over-center spring throws the contact strip'}


def good_script():
    s = json.load(open(W.P.script_path('light_switch')))
    return {k: s[k] for k in ('title', 'beats', 'keywords', 'description', 'ending_type')}


class Writer(unittest.TestCase):
    def test_a_good_film_is_written_and_marked(self):
        calls = []
        def ask(system, prompt, label):
            calls.append(label)
            if 'facts' in label: return {'false': []}
            return good_script() if 'script' in label else W.P.load('light_switch')
        rec, files = W.write_film(ROW, [], ask, say=lambda *a: None)
        self.assertEqual(rec['state'], 'look_started'); self.assertEqual(len(files), 3)
        self.assertEqual((rec['script_tries'], rec['scene_tries']), (1, 1))
        script = json.loads(next(v for k, v in files.items() if str(k).endswith('test_switch.json')))
        self.assertEqual(script['visual_idea'], 'hero_orbit')            # picked by the code, not by the AI
        self.assertIn('ht3d_compile', next(v for k, v in files.items() if str(k).endswith('.py')))

    def test_problems_go_back_to_the_writer(self):
        prompts = []
        def ask(system, prompt, label):
            prompts.append((label, prompt))
            if 'facts' in label: return {'false': []}
            if 'script' in label:
                s = good_script()
                if 'try 1' in label: s['beats'][0]['say'] = 'Why does a light switch snap? ' + s['beats'][0]['say']
                return s
            sc = copy.deepcopy(W.P.load('light_switch'))
            if 'try 1' in label: sc['parts'].append({'name': 'left_hand', 'kind': 'ball', 'at': [0.2, 0, 0.1], 'r': 0.01, 'mat': 'red'})
            return sc
        rec, files = W.write_film(ROW, [], ask, say=lambda *a: None)
        self.assertEqual((rec['script_tries'], rec['scene_tries']), (2, 2))
        self.assertTrue(any('try 2' in l and 'question word' in p for l, p in prompts))
        self.assertTrue(any('scene' in l and 'try 2' in l and 'no people' in p for l, p in prompts))

    def test_a_false_statement_sends_the_script_back(self):
        n = {'facts': 0}
        def ask(system, prompt, label):
            if 'facts' in label:
                n['facts'] += 1; return {'false': ['Electricity jumps the gap - wrong for a test']} if n['facts'] == 1 else {'false': []}
            return good_script() if 'script' in label else W.P.load('light_switch')
        rec, files = W.write_film(ROW, [], ask, say=lambda *a: None)
        self.assertEqual(rec['script_tries'], 2)

    def test_a_film_that_keeps_failing_is_not_made(self):
        def ask(system, prompt, label):
            if 'facts' in label: return {'false': []}
            if 'script' in label: return good_script()
            return {'parts': []}
        rec, files = W.write_film(ROW, [], ask, say=lambda *a: None)
        self.assertEqual(rec['state'], 'write_failed'); self.assertEqual(files, {}); self.assertTrue(rec['reason'].startswith('scene:'))

    def test_too_long_and_a_dead_ai(self):
        s = good_script(); s['beats'][1]['say'] += ' and more words' * 10
        full = dict(s, topic='x', visual_idea='hero_orbit')
        self.assertTrue(any('words' in p for p in W.script_problems('x', full, [])))
        def ask(system, prompt, label): raise RuntimeError('no free model answered')
        rec, files = W.write_film(ROW, [], ask, say=lambda *a: None)
        self.assertEqual(rec['state'], 'write_failed'); self.assertEqual(files, {})

    def test_settle_and_pick(self):
        w = {'films': [{'topic': 'a', 'state': 'look_started', 'at': '2026-12-27T10:00:00Z'}, {'topic': 'b', 'state': 'look_started', 'at': '2026-12-27T11:00:00Z'},
                       {'topic': 'c', 'state': 'look_started', 'at': '2026-12-26T11:00:00Z'}]}
        runs = {'a': {'id': 1, 'status': 'completed', 'conclusion': 'success'}, 'b': {'id': 2, 'status': 'completed', 'conclusion': 'failure'}, 'c': {'id': 3, 'status': 'in_progress', 'conclusion': None}}
        w['films'][0]['topic'] = 'light_switch'; runs['light_switch'] = runs.pop('a')      # a real film that passes today's dry run
        W.settle(w, runs.get, say=lambda *a: None)
        self.assertEqual([f['state'] for f in w['films']], ['look_passed', 'look_refused', 'look_started'])
        late = {'films': [{'topic': 'no_such_film_files', 'state': 'look_started'}]}
        W.settle(late, lambda t: {'id': 9, 'status': 'completed', 'conclusion': 'success'}, say=lambda *a: None)
        self.assertEqual(late['films'][0]['state'], 'write_failed')            # passed the look, fails today's dry run: written again
        w['films'][0]['topic'] = 'a'
        bank = {'topics': [{'topic': 'a'}, {'topic': 'light_switch'}, {'topic': 'never_written_topic', 'machine': 'm', 'fact': 'f'}]}
        row, why = W.pick(bank, w, '2026-12-27'); self.assertIsNone(row); self.assertIn('written today', why)        # 2 a day
        row, why = W.pick(bank, w, '2026-12-28'); self.assertEqual(row['topic'], 'never_written_topic')              # skips made ones
        self.assertNotEqual(W.free_idea([{'visual_idea': 'hero_orbit'}]), 'hero_orbit')
        five = [{'visual_idea': i} for i in ('macro_flyby', 'slow_motion', 'hero_orbit', 'xray', 'top_down')]
        self.assertEqual(W.free_idea(five), 'rack_focus')                       # the live case of 2026-12-27: all four camera ideas were used
        failed = {'films': [{'topic': 'never_written_topic', 'state': 'write_failed', 'fails': 1, 'at': '2026-12-27T00:00:00Z'}]}
        one = {'topics': [bank['topics'][2], {'topic': 'another_new_topic', 'machine': 'm', 'fact': 'f'}]}
        self.assertEqual(W.pick(one, failed, '2026-12-28')[0]['topic'], 'never_written_topic')   # a failed topic is tried again
        failed['films'][0]['fails'] = 3
        self.assertEqual(W.pick(one, failed, '2026-12-28')[0]['topic'], 'another_new_topic')     # but not for ever: the next machine is taken

    def test_beat_names_are_made_by_the_code(self):
        s = good_script(); s['beats'][0]['action'] = 'Adding the Push-Spring now'; s['beats'][1]['action'] = 'adding_the_push_spring_again'
        s['keywords'] = [{'beat': 'Adding the Push-Spring now', 'word': 'x'}]
        W.tidy_names(s); names = [b['action'] for b in s['beats']]
        self.assertEqual(len(set(names)), len(names)); self.assertTrue(all(W.re.fullmatch(r'[a-z][a-z0-9_]{1,15}', n) for n in names), names)
        self.assertEqual(s['keywords'][0]['beat'], names[0])

    def test_a_retry_shows_the_writer_its_last_answer(self):
        prompts = []
        def ask(system, prompt, label):
            prompts.append(prompt)
            if 'facts' in label: return {'false': []}
            s = good_script()
            if 'try 1' in label: s['beats'] = s['beats'][:3]
            return s if 'script' in label else W.P.load('light_switch')
        W.write_film(ROW, [], ask, say=lambda *a: None)
        self.assertTrue(any('Your last answer was' in p and '7 to 9 beats' in p for p in prompts))

    def test_the_bank_is_whole(self):
        bank = json.load(open(W.BANK)); topics = [r['topic'] for r in bank['topics']]
        self.assertEqual(len(topics), len(set(topics))); self.assertGreaterEqual(len(topics), 25)
        for r in bank['topics']: self.assertTrue(r['machine'] and len(r['fact'].split()) >= 12, r['topic'])


if __name__ == '__main__':
    unittest.main()
