"""One-time Geary Town YouTube key (run on the Mac, owner 2026-12-15).

What it does:
  1. asks for the Google "Desktop app" client JSON you already used for ShelfMade/MindLore/Doodles (same Google API app),
  2. opens Google sign-in: pick the Geary Town Google account and the Geary Town channel, then press Allow,
  3. checks the key really belongs to Geary Town (channel UCj9nEDXYrXoy4jGYrs9PRNA),
  4. copies the key to the clipboard. Paste it as the GitHub secret YT_REFRESH_TOKEN_GEARY in shelfmade-dashboard.
The key is never printed or saved to a file.
Run:  python3 geary_youtube_key.py"""
import base64, hashlib, json, secrets, subprocess, sys, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

GEARY = 'UCj9nEDXYrXoy4jGYrs9PRNA'
# 2026-12-17: THIS IS THE STALE COPY. The live one is geary-town/kids_engine/geary_youtube_key.py - run that.
# Kept in step so nobody runs this one and gets a key that cannot change a posted video or upload subtitles.
SCOPES = ('https://www.googleapis.com/auth/youtube.upload '
          'https://www.googleapis.com/auth/youtube.readonly '
          'https://www.googleapis.com/auth/youtube.force-ssl')


def main():
    path = Path(input('Drag the Google Desktop client JSON file here, then press Enter: ').strip().strip("'\""))
    c = json.loads(path.read_text()).get('installed') or {}
    if not c.get('client_id', '').endswith('.apps.googleusercontent.com'): sys.exit('That is not a Desktop app client JSON.')
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    got = {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get('state', [''])[0] != state:
                self.send_response(400); self.end_headers(); return
            got.update(code=q.get('code', [''])[0]); self.send_response(200); self.end_headers()
            self.wfile.write(b'Done. Go back to the Terminal window.')

    srv = HTTPServer(('127.0.0.1', 0), H); srv.timeout = 1
    redirect = 'http://127.0.0.1:%d/callback' % srv.server_port
    p = {'client_id': c['client_id'], 'redirect_uri': redirect, 'response_type': 'code', 'scope': SCOPES, 'state': state,
         'code_challenge': challenge, 'code_challenge_method': 'S256', 'access_type': 'offline', 'prompt': 'consent select_account'}
    print('A browser opens. Choose the Geary Town Google account and the Geary Town channel, then Allow.')
    subprocess.run(['open', 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode(p)])
    end = time.time() + 300
    while not got and time.time() < end: srv.handle_request()
    if not got.get('code'): sys.exit('Sign-in was cancelled or took more than 5 minutes. Run it again.')
    body = urllib.parse.urlencode({'client_id': c['client_id'], 'client_secret': c.get('client_secret', ''), 'code': got['code'],
                                   'code_verifier': verifier, 'redirect_uri': redirect, 'grant_type': 'authorization_code'}).encode()
    tok = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', body,
                                                                  {'Content-Type': 'application/x-www-form-urlencoded'})))
    me = json.load(urllib.request.urlopen(urllib.request.Request('https://www.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true',
                                                                 headers={'Authorization': 'Bearer ' + tok['access_token']})))
    ids = [i['id'] for i in me.get('items', [])]
    if ids != [GEARY]: sys.exit('That sign-in is not the Geary Town channel (%s). Run it again and pick Geary Town.' % ids)
    if not tok.get('refresh_token'): sys.exit('Google gave no long-term key. Run it again (it asks for consent every time).')
    subprocess.run(['pbcopy'], input=tok['refresh_token'].encode(), check=True)
    print('OK: Geary Town confirmed. The key is copied to your clipboard.')
    print('Now open https://github.com/zerenaod-ux/shelfmade-dashboard/settings/secrets/actions/new')
    print('Name: YT_REFRESH_TOKEN_GEARY   Value: paste (Command V), then Add secret.')


if __name__ == '__main__':
    main()
