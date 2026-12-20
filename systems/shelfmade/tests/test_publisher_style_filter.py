"""2026-12-20: proves Buffer is never handed an old-look ShelfMade video while posting-slots.json has new_style_only."""
import importlib.util, json, os, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]

def load_pub():
    os.environ['PUBLISH_BRAND'] = 'shelfmade'
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location('publisher_t', ROOT / 'publisher.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

OLD = [{'id': 'gh555-instagram', 'platform': 'instagram'}, {'id': 'gh557-instagram', 'platform': 'instagram'}]
NEW = [{'id': 'gh700-instagram', 'platform': 'instagram', 'style': 'creative'}]

def test_live_config_has_new_style_only():
    assert json.loads((ROOT / 'posting-slots.json').read_text()).get('new_style_only') is True

def test_no_new_waiting_books_nothing_old():
    m = load_pub()
    assert m.style_filter(list(OLD), {'new_style_only': True}, set()) == []

def test_mixed_keeps_only_new():
    m = load_pub()
    assert m.style_filter(OLD + NEW, {'new_style_only': True}, set()) == NEW

def test_live_config_books_no_old():
    m = load_pub()
    cfg = json.loads((ROOT / 'posting-slots.json').read_text())
    assert m.style_filter(list(OLD), cfg, set()) == []

def test_switch_off_brings_backup_back():
    m = load_pub()
    assert m.style_filter(list(OLD), {'new_style_only': False}, set()) == OLD
