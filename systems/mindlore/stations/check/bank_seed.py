"""2026-12-20: seed the verified study bank. Each candidate goes through the LIVE strict check (OpenAlex, Semantic Scholar,
Wikipedia); only those matched to a real paper are written to data/mindlore/verified-claims.json. Nothing is trusted by name."""
import sys, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
import story_rules as sr
C = [
 ('Killingsworth and Gilbert', 2010, 'A wandering mind is an unhappy mind', 'people report their mind wandering in nearly half of waking moments, and they are less happy when it wanders'),
 ('Roger Ekirch', 2001, 'Sleep We Have Lost: Pre-industrial Slumber in the British Isles', 'historical records show people in pre-industrial Britain slept in two segments, a first and a second sleep, with a waking interval at night'),
 ('Simons and Chabris', 1999, 'Gorillas in our midst: sustained inattentional blindness for dynamic events', 'about half of observers counting basketball passes failed to notice a person in a gorilla suit walking through the scene'),
 ('Rosenthal and Jacobson', 1968, 'Pygmalion in the classroom', 'teacher expectations about students led to higher measured intelligence gains in those students'),
 ('Thomas Gilovich', 2000, 'The spotlight effect in social judgment', 'people overestimate how many others notice their embarrassing shirt, the spotlight effect'),
 ('Daniel Kahneman', 1993, 'When more pain is preferred to less: adding a better end', 'people chose to repeat a longer cold water trial whose end was slightly warmer, preferring more pain with a better end'),
 ('Elizabeth Loftus and John Palmer', 1974, 'Reconstruction of automobile destruction: An example of the interaction between language and memory', 'the verb smashed in a question raised speed estimates and false memories of broken glass after watching a car crash film'),
 ('Robert Zajonc', 1968, 'Attitudinal effects of mere exposure', 'repeated exposure to a stimulus makes people like it more, the mere exposure effect'),
 ('Leon Festinger and James Carlsmith', 1959, 'Cognitive consequences of forced compliance', 'participants paid one dollar to call a boring task interesting later rated it more enjoyable than those paid twenty dollars'),
 ('Lee Ross', 1977, 'The false consensus effect: An egocentric bias in social perception and attribution processes', 'people overestimate how many others share their own choices and opinions, the false consensus effect'),
 ('Justin Kruger and David Dunning', 1999, 'Unskilled and unaware of it', 'people scoring lowest on tests of humor, grammar and logic greatly overestimated their own performance and ability'),
 ('Bibb Latane and John Darley', 1968, 'Group inhibition of bystander intervention in emergencies', 'participants alone reported smoke filling a room far more often than participants sitting with passive others'),
 ('John Darley and Daniel Batson', 1973, 'From Jerusalem to Jericho: A study of situational and dispositional variables in helping behavior', 'seminary students in a hurry were much less likely to stop and help a person slumped in a doorway'),
 ('Stanley Milgram', 1963, 'Behavioral study of obedience', 'most participants obeyed an experimenter and gave what they believed were strong electric shocks to another person'),
 ('Solomon Asch', 1956, 'Studies of independence and conformity: A minority of one against a unanimous majority', 'participants often conformed to a unanimous group giving an obviously wrong answer about line length'),
 ('Walter Mischel', 1972, 'Cognitive and attentional mechanisms in delay of gratification', 'children waiting for a bigger reward waited longer when they distracted themselves instead of looking at the treats'),
 ('Hermann Ebbinghaus', 1885, 'Memory: A contribution to experimental psychology', 'memory for nonsense syllables drops fast in the first hours and then levels off, the forgetting curve'),
 ('Ellen Langer', 1978, 'The mindlessness of ostensibly thoughtful action: The role of placebic information in interpersonal interaction', 'people let someone cut in line at a copier more often when a reason was given, even an empty one'),
]
ok_list, why = [], {}
for who, yr, paper, claim in C:
    c = {'claim': claim, 'who': who, 'year': str(yr), 'paper': paper}
    try: ok, w = sr.match_claim(c)
    except Exception as e: ok, w = False, 'unreachable %s' % str(e)[:60]
    print('%-40s %s %s' % (who, yr, ('OK ' if ok else 'NOT MATCHED ') + w), flush=True)
    if ok: ok_list.append(c); why[(who.lower(), str(yr))] = w
b = sr.bank_add(ok_list, str(ROOT), why)
print('BANK: %d matched of %d candidates; bank now %d' % (len(ok_list), len(C), len(b)))
# number rule proof (a clock time and an ordinal are not statistics; an unsourced 30 percent still is)
d = {'sections': [{'narration': 'People woke around 3 a.m. in the 19th century. About 30 percent did.'}], 'claims': []}
print('NUMBERS LEFT FOR CHECKING:', sr.NUM.findall(sr.NOT_STAT.sub(' ', d['sections'][0]['narration'])))
