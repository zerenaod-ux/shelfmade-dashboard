import importlib.util, pathlib
p = pathlib.Path(__file__).resolve().parents[3] / '.github' / 'scripts' / 'wb_history_merge.py'
spec = importlib.util.spec_from_file_location('m', p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def test_new_entry_with_pattern_appended_once():
    base = [{'topic': 'a'}]; mine = [{'topic': 'a'}, {'topic': 'b', 'opening_pattern': 'dare'}]
    assert m.merge(base, mine, [{'topic': 'a'}, {'topic': 'x'}]) == [{'topic': 'a'}, {'topic': 'x'}, {'topic': 'b', 'opening_pattern': 'dare'}]

def test_old_entry_annotated_not_duplicated():
    base = [{'topic': 'a'}, {'topic': 'b'}]; mine = [{'topic': 'a', 'opening_pattern': 'question', 'opening': 'Why?'}, {'topic': 'b'}]
    out = m.merge(base, mine, [{'topic': 'a'}, {'topic': 'b'}, {'topic': 'c'}])
    assert len(out) == 3 and out[0]['opening_pattern'] == 'question'

def test_second_use_of_same_book_still_recorded():
    base = [{'topic': 'a'}]; mine = [{'topic': 'a'}, {'topic': 'a'}]
    assert m.merge(base, mine, [{'topic': 'a'}, {'topic': 'x'}]) == [{'topic': 'a'}, {'topic': 'x'}, {'topic': 'a'}]
