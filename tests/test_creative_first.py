"""2026-12-14: creative-style ShelfMade videos post before older-style ones. Only builds made with WB_CREATIVE carry
STYLE.txt -> style=creative, so the daily (older-style) queue is unchanged until the daily switch is applied."""
import publisher


def test_shelfmade_creative_posts_first_and_keeps_order(monkeypatch):
    monkeypatch.setattr(publisher, 'BRAND', 'shelfmade')
    w = [{'id': 'a'}, {'id': 'b', 'style': 'creative'}, {'id': 'c'}, {'id': 'd', 'style': 'creative'}]
    assert [i['id'] for i in publisher.creative_first(w)] == ['b', 'd', 'a', 'c']
    plain = [{'id': 'a'}, {'id': 'c'}]
    assert publisher.creative_first(plain) == plain           # no creative item: nothing moves
