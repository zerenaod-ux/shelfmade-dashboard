"""tools/test_all.py, the one command for the whole suite (2026-12-21): its red/green decision and its gap check."""
import importlib.util, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('test_all_tool', ROOT / 'tools' / 'test_all.py')
ta = importlib.util.module_from_spec(spec); spec.loader.exec_module(ta)


class Decision(unittest.TestCase):
    def test_a_new_red_test_is_reported(self):
        new, stale, known = ta.compare({'a': 'pass', 'b': 'fail'}, {})
        self.assertEqual((new, stale, known), (['b'], [], []))

    def test_a_listed_red_test_is_known_not_new(self):
        new, stale, known = ta.compare({'b': 'fail'}, {'b': {'why': 'x'}})
        self.assertEqual((new, stale, known), ([], [], ['b']))

    def test_a_listed_test_that_passes_again_must_come_off_the_list(self):
        new, stale, known = ta.compare({'b': 'pass'}, {'b': {'why': 'x'}})
        self.assertEqual((new, stale, known), ([], ['b'], []))

    def test_a_listed_test_that_no_longer_exists_must_come_off_the_list(self):
        self.assertEqual(ta.compare({}, {'gone': {'why': 'x'}})[1], ['gone'])

    def test_a_machine_dependent_entry_may_pass_or_fail(self):
        led = {'font': {'env': True, 'why': 'needs a font'}}
        self.assertEqual(ta.compare({'font': 'pass'}, led), ([], [], []))
        self.assertEqual(ta.compare({'font': 'fail'}, led), ([], [], ['font']))


class Coverage(unittest.TestCase):
    def test_every_test_file_in_the_repo_is_run_by_some_group(self):
        self.assertEqual(ta.uncovered(), [])

    def test_every_file_of_tests_is_its_own_group(self):
        names = {n for n, _ in ta.groups()}
        for p in (ROOT / 'tests').glob('test_*.py'):
            self.assertIn('tests/' + p.name, names)

    def test_every_known_red_line_has_a_class_and_a_reason(self):
        import json
        for k, e in json.loads(ta.LEDGER.read_text())['tests'].items():
            self.assertTrue(e.get('class') and len(e.get('why', '')) > 30, k)


class Offline(unittest.TestCase):
    def test_the_offline_plugin_blocks_outside_hosts_and_allows_this_machine(self):
        import os, socket, subprocess
        code = ("import socket,_offline_plugin\n"
                "try:\n socket.create_connection(('example.com',80),timeout=2); print('REACHED')\n"
                "except OSError as e: print('BLOCKED' if 'offline' in str(e) else 'OTHER '+str(e))\n"
                "s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(1)\n"
                "c=socket.create_connection(s.getsockname(),timeout=2); print('LOCAL OK'); c.close(); s.close()\n")
        env = dict(os.environ, STUDIO_TESTS_OFFLINE='1', PYTHONPATH=str(ROOT / 'tools'))
        out = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=env).stdout.split('\n')
        self.assertEqual(out[:2], ['BLOCKED', 'LOCAL OK'])


if __name__ == '__main__':
    unittest.main()
