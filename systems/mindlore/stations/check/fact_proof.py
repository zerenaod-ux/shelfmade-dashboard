"""LIVE proof of the strict source check (2026-12-20): runs the real OpenAlex and Wikipedia search on an invented and a true script.
Exit 1 if the invented one passes or the true one fails."""
import sys, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
import story_rules as sr
_real = sr._get
def loud(url):
    r = _real(url)
    items = r.get('results') or (r.get('query') or {}).get('search') or []
    print('    search:', url.split('filter=')[-1][:110] if 'openalex' in url else url.split('srsearch=')[-1][:90], '->', len(items), 'results;', ' | '.join(str(x.get('title', ''))[:60] for x in items[:3]))
    return r
INVENTED = {'sections': [{'narration': 'You pick what you know. 70 percent of decisions favor the familiar. Anthony Greenwald showed it in 1998.'}],
            'claims': [{'claim': '70% of decisions favor the familiar option', 'who': 'Anthony Greenwald', 'year': '1998', 'place': 'University of Washington', 'paper': 'The familiarity preference in everyday decisions'}]}
t = json.load(open(ROOT / 'systems/mindlore/test-stories/st-261220-icewt.json'))
# the card #700 script, with its first claim also naming the 60 second trial the narration says (in memory only; the card is not touched)
t['claims'][0]['claim'] = 'Participants held a hand in cold water for 60 seconds, then for 90 seconds whose last 30 seconds were about one degree warmer; about 69 percent chose to repeat the longer trial'
ok = True
for name, d in (('INVENTED (must be refused)', INVENTED), ('TRUE ice water script (must pass)', t)):
    bad, rep = sr.verify_strict(d, loud)
    print('==', name); [print('  ', r) for r in rep]; [print('   REFUSED:', b) for b in bad]
    if name.startswith('INVENTED') and not bad: ok = False
    if name.startswith('TRUE') and bad: ok = False
sp = json.load(open(ROOT / 'systems/mindlore/test-stories/st-261220-spotl.json'))
bad, rep = sr.verify_strict(sp, loud); print('== TRUE spotlight script (must pass)'); [print('  ', r) for r in rep]; [print('   REFUSED:', b) for b in bad]
if bad: ok = False
# REPORT ONLY: how the last 20 real MindLore scripts would fare (a high refusal rate would starve the daily build)
import glob, os
files = sorted(glob.glob(str(ROOT / 'story-shorts/mindlore/*.json')), key=os.path.basename)[-20:]   # names carry the date (st-YYMMDD-...)
passed = 0
for f in files:
    d = json.load(open(f)); b, r = sr.verify_strict(d)
    passed += not b; print('RECENT', os.path.basename(f), 'PASS' if not b else 'REFUSED: ' + '; '.join(x[:70] for x in b[:2]))
print('RECENT SCRIPTS PASSING: %d of %d' % (passed, len(files)))
print('PROOF', 'PASSED' if ok else 'FAILED'); sys.exit(0 if ok else 1)
