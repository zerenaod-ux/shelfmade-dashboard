"""Read-only: print the Buffer status of posts by id (2026-12-15, owner asked why Doodles did not show).
Env: BUFFER_TOKEN, IDS (comma list)."""
import json, os, urllib.request
q = 'query($i:PostInput!){post(input:$i){id status dueAt sentAt externalLink channelService error{message}}}'
for pid in [x for x in os.environ['IDS'].split(',') if x]:
    body = json.dumps({'query': q, 'variables': {'i': {'id': pid}}}).encode()
    req = urllib.request.Request('https://api.buffer.com', body, {'Authorization': 'Bearer ' + os.environ['BUFFER_TOKEN'], 'Content-Type': 'application/json'})
    try:
        print(pid, json.dumps(json.load(urllib.request.urlopen(req, timeout=60))))
    except urllib.error.HTTPError as e:
        print(pid, 'HTTP', e.code, e.read()[:400])
