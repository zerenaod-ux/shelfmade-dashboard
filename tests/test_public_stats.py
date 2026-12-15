"""public_stats.py (2026-12-14): parsing YouTube's public feed and pages, and the 24 hour value."""
import public_stats as P

FEED = '''<feed><entry><yt:videoId>IQWDAKYzfV8</yt:videoId><title>Why a Tiny Ball Locks Your Seatbelt &amp; More</title>
<published>2026-12-14T18:31:32+00:00</published><media:community><media:starRating count="37" average="5.00" min="1" max="5"/>
<media:statistics views="1160"/></media:community></entry></feed>'''


def test_feed_parses_views_likes_and_time():
    v = P.parse_feed(FEED)[0]
    assert v == {'id': 'IQWDAKYzfV8', 'title': 'Why a Tiny Ball Locks Your Seatbelt & More', 'published': '2026-12-14T18:31:32+00:00', 'views': 1160, 'likes': 37}


def test_watch_page_and_subscribers():
    assert P.parse_watch('"viewCount":"1222" ... like this video along with 9 other people') == (1222, 9)
    assert P.parse_subs('"subscriberCountText":{"accessibility":{"accessibilityData":{"label":"1.2K subscribers"') == '1200'
    assert P.parse_subs('... 12 subscribers"') == '12'


def test_value_at_24_hours_between_readings():
    pub = '2026-12-14T00:00:00+00:00'
    s = [['2026-12-14T18:00:00+00:00', 600, 30], ['2026-12-15T06:00:00+00:00', 1200, 42]]
    assert P.value_at(s, pub) == {'views': 900, 'likes': 36}
    assert P.value_at(s[:1], pub) is None                     # no reading after 24 hours yet
    assert P.value_at([['2026-12-17T01:00:00+00:00', 9, 1]], pub) is None   # first reading far too late


def test_style_by_time():
    import public_stats as p
    m = {'@times': [('howitticks', p.ts('2026-12-14T18:30:00.000Z'), '3D')]}
    assert p.style_by_time(m, 'howitticks', '2026-12-14T18:31:32+00:00') == '3D'
    assert p.style_by_time(m, 'howitticks', '2026-12-14T19:31:32+00:00') == ''
    assert p.style_by_time(m, 'mindlore', '2026-12-14T18:31:32+00:00') == ''
