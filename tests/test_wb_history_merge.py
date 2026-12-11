import importlib.util, pathlib, unittest
p = pathlib.Path(__file__).resolve().parents[1] / ".github/scripts/wb_history_merge.py"
spec = importlib.util.spec_from_file_location("wbm", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class WbHistoryMerge(unittest.TestCase):
    def test_parallel_jobs_keep_both_new_topics(self):
        base = [{"topic": "a"}]
        short1 = base + [{"topic": "b"}]
        latest_after_short2 = base + [{"topic": "c"}]
        self.assertEqual(m.merge(base, short1, latest_after_short2), [{"topic": "a"}, {"topic": "c"}, {"topic": "b"}])

    def test_no_duplicates_on_retry(self):
        base = [{"topic": "a"}]
        mine = base + [{"topic": "b"}]
        self.assertEqual(m.merge(base, mine, mine), mine)

if __name__ == "__main__":
    unittest.main()
