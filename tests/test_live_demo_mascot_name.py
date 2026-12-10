"""2026-12-10: MindLore bubbles read "Brainy Your focus". The mascot's name is stripped from every line."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live_demo as L


class MascotName(unittest.TestCase):
    def test_name_removed_and_capitalised(self):
        self.assertEqual(L.no_name({'kind': 'reaction', 'text': 'Brainy Gift of idle time'})['text'], 'Gift of idle time')
        self.assertEqual(L.no_name({'kind': 'reaction', 'text': 'brainy: why boredom?'})['text'], 'Why boredom?')

    def test_lists_and_other_fields(self):
        b = L.no_name({'kind': 'zoom', 'labels': ['Brainy focus', 'idle'], 'emoji': '🤯'})
        self.assertEqual(b['labels'], ['focus', 'idle'])
        self.assertEqual(b['emoji'], '🤯')

    def test_normal_lines_untouched(self):
        self.assertEqual(L.no_name({'kind': 'reaction', 'text': 'Me, opening my 47th tab.'})['text'], 'Me, opening my 47th tab.')
        self.assertEqual(L.no_name({'kind': 'reaction', 'text': 'Brainstorm time'})['text'], 'Brainstorm time')

    def test_prompt_forbids_the_name(self):
        self.assertIn('never write the mascot name in the line', Path(L.__file__).read_text())


if __name__ == '__main__':
    unittest.main()
