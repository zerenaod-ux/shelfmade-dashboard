"""MOVED 2026-12-14: Geary Town publishing now runs in zerenaod-ux/content-engine publish/kids_publisher.py
(own Buffer account, YouTube only, made for kids). This gate stays for older calls and never posts.
Geary Town publisher gate (2026-12-15). Publishing stays OFF until the owner has made the channel and connected it to
Buffer. Both must be true before anything is posted:
  1. kids_engine/status.json "publishing" is "on" (the owner turns it on), and
  2. a Buffer channel id is set: env GEARY_BUFFER_CHANNEL or status.json "buffer_channel_id".
Until then every call says why it is off and posts nothing. When it is on, posting goes through the existing Buffer
publisher with madeForKids true (YouTube kids rules), never through the How It Ticks channel.
Usage: python -m kids_engine.publish status"""
import json, os, sys
from pathlib import Path

STATUS = Path(__file__).resolve().parent / 'status.json'


def gate(status=None, env=None):
    """(on, reason)."""
    st = status if status is not None else json.loads(STATUS.read_text()); env = os.environ if env is None else env
    if st.get('publishing') != 'on': return False, 'publishing is off (draft until the owner makes the channel)'
    cid = env.get('GEARY_BUFFER_CHANNEL') or st.get('buffer_channel_id')
    if not cid: return False, 'no Buffer channel for Geary Town yet'
    return True, 'on: Buffer channel ' + cid


def post(video, title, description, status=None, env=None):
    on, why = gate(status, env)
    if not on:
        print('NOT POSTED:', why); return {'posted': False, 'reason': why}
    raise NotImplementedError('Turned on by the owner: connect to the Buffer publisher with madeForKids=true here.')


if __name__ == '__main__':
    print(gate()[1]) if sys.argv[1:] == ['status'] else print(__doc__)
