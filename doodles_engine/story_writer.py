"""Writes new AnimationDoodles stories (free Gemini key from data/secrets.json) into data/doodles/story_pool.json.
Run: <img-lab python> story_writer.py [N]   - adds N new stories (default 3). Uses only the standard library."""
import json,os,re,sys,time,urllib.request,urllib.error
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;POOL=ROOT/'data/doodles/story_pool.json'
sys.path.insert(0,str(HERE));import stories
TOPICS=[   # DRAMA_TOPICS (owner 2026-11-14): funny, dramatic, attention-grabbing face-to-face situations; no texting/email/phone-message plots
"Leo finds out Mia secretly rated his cooking 2 out of 10 on a family group poll","a petty war over who gets the good chair at the podcast desk","Leo accuses Mia of stealing his signature laugh","Mia catches Leo rehearsing a fake argument he plans to win later","Leo brings a lawyer-style 'evidence folder' to prove Mia ate his fries","the dramatic breakup between Leo and his favorite hoodie","Leo swears he is a morning person, live on air, at 4 AM","Mia reveals Leo cried at a cartoon about a toaster","a fake award show where Leo wins 'most dramatic sigh'","Leo is convinced the plant on the desk hates him","Mia challenges Leo to go 60 seconds without exaggerating","Leo's dramatic villain monologue about people who clap when planes land","the great cereal-first-or-milk-first trial, with Mia as judge","Leo confesses he has never actually seen the movie he quotes daily","Mia exposes Leo's 'secret talent' and it is terrible","Leo plans a revenge prank and it backfires on him in real time","a jealous rivalry with Mia's new houseplant","Leo tries to win an argument using only famous movie lines","Mia makes Leo choose: lose all snacks forever or lose his opinions","Leo's dramatic apology to a chair he bumped into","the podcast guest who never showed up and Leo plays both parts","Leo insists he could survive a week in the wild, then a moth lands on him","Mia reads Leo's childhood diary out loud","a heated debate about whether a hot dog is a sandwich","Leo tries to look mysterious and keeps knocking things over","Mia bets Leo cannot keep a secret for one episode","Leo dramatically quits the podcast and comes back 10 seconds later","the battle over the last donut, slow-motion style","Leo is sure the coffee machine is plotting against him","Mia asks one simple question and Leo spirals into a full conspiracy theory"]
RULES="""You write 40-to-60-second funny animated skits starring LEO (goofy, dramatic, makes everything bigger than it is, yellow hoodie) and MIA (quick-witted best friend, teasing but kind, teal sweater). They talk like REAL people: fast, casual, simple words. NOT a lesson. NOT psychology. No big words, no science words, no concept names, no studies, no statistics.
Return ONE JSON object: {"id":"kebab-slug","title":"names the everyday FEELING plainly, the way a viewer would say it, 4-9 words, ending with ONE fitting emoji, e.g. When One Rude Comment Ruins Your Day 😤 (vidIQ 2026-12-09: feeling titles won); never a yes/no question","concept":"UPPERCASE FUNNY LABEL (2-4 words)","mood":"one of curious|warm|mysterious|reflective|dramatic|calm - pick by the feel of THIS story (dramatic for fights and panic, warm for sweet moments, curious for mystery)","insight":"one funny line that sums it up (max 70 chars)","caption":"1-2 sentence hook for social media, simple words",
"explain_shot":3,"place":"one everyday place, a few words","shots":[ exactly 6 of {"scene":"...","focus":"both|leo|mia","lines":[{"who":"leo|mia","feel":"confident|deadpan|sheepish|panicked|warm|tired|excited|hopeful|amused|anxious","beat":"snap|quick|normal|pause","text":"..."}]} ]}
BEAT = how fast this line comes AFTER the previous line. snap = jumps in right away, even cuts in (use for comebacks, 'wait-', 'excuse me?'); quick = answers fast; normal = a normal reply; pause = a real beat of silence first (use ONLY when the line needs it: shock, awkward truth, thinking, sad-funny). Use snap or quick for most lines, at most 2 pauses in the whole video, and put each pause where the silence itself is funny.
STRUCTURE (a tiny story, not a lecture): shot 1 HOOK starts in the middle of the problem, no intro; shot 2 the problem gets bigger because of what Leo does; shot 3 it gets even funnier (a twist or a rule-of-three joke); shot 4 the BIG funny moment or reveal; shot 5 the last twist, a comeback or a sweet little moment; shot 6 LOOP: ONE line only, it is the LAST line of the whole video and is a question or unfinished thought that the very FIRST line of shot 1 naturally answers or continues, so it replays like one endless chat. No moral, no tip, no sign-off, no 'follow'. Pick explain_shot=3 (just the index of the big funny moment).
SIZE: whole video 95 to 115 spoken words (finished media must be 40 to 60 seconds). 2026-12-18: was 70-88 words / under 50 s. Every video on this channel past 200 views is about 66 s (277, 267 and 236 views); every Short since the 22-40 s switch on Dec 11 got under 10. Owner raised it. 1-2 lines per shot, each line 2 to 9 words, often just 2 to 5. The FIRST line is 8 words or fewer and starts instantly with a bold funny claim, confession, accusation or question (never a greeting, never 'Did you know').
SCENE rules (very important, pictures are AI-made): describe an everyday setting + props + body language. ACTION COMEDY (owner 2026-12-12, replaces the old podcast desk; owner 2026-12-13: shot 1 must SHOW the funny problem with the body, readable with the sound off, because it plays silently first; EVERY shot's scene is a DIFFERENT physical action or bit, never just two people standing face to face: e.g. a chase, a slip, a dance, hiding, juggling, a tug of war with a prop, a dramatic fall onto the couch): Leo and Mia are standing together in ONE real everyday place for the whole video (put it in the top-level field "place", for example 'a bright home kitchen' or 'a sunny city park'). The video is a funny physical moment, not a sit-down talk: in every shot one of them DOES something big and visible with their body (jumps back, waves both arms, points, ducks, spins around, grabs the other's arm, stomps, hides behind a hand, celebrates, slumps), so the joke is seen as well as heard. Keep both in the same place and facing the camera three-quarters so faces stay visible. Faces never hidden by hands, props or hair. Describe closed-mouth expressions only (worried eyes, smirk, raised eyebrow) - NEVER shouting, screaming, laughing with open mouth or anything with teeth. No text, signs, screens with writing or logos in the scene. ONLY Leo and Mia exist in the story: never name or talk about any other person (no Dave, no boss, no mom; owner 2026-12-13: a story about an unseen Dave was confusing), and never put any other person (boss, neighbour, roommate, waiter) in a scene; they are only talked about. Do not describe microphones or clothes (the look is added automatically). Max 30 words per scene."""
BASE_RULES=RULES
SHORT_RULES="""Write a complete 40–60-second animated comedy between best friends Leo and Mia, with 45–58 spoken words in at most 10 turns across exactly six shots (leave time for the moves). Actual finished media must be 40–60 seconds. (The old note here said "vidIQ 2026-12-09: 66-second Shorts were swiped away". THAT WAS RETENTION PERCENT, NOT VIEWS, and it was wrong to act on: the channel's three best videos ever are all 66 s. Corrected 2026-12-18.) Keep the existing characters and picture safety rules; one real everyday place per video (field "place"), physical comedy in every shot.
Use exactly these machine values: who is lowercase leo or mia; focus is both, leo or mia; explain_shot is integer 3. Use the same JSON shape: id, title, concept (short everyday topic, no lecture), insight, caption, explain_shot, shots with scene, focus and lines (who, feel, beat, text). Each shot has one to two turns; each turn is two to ten words. First line is at most eight words and IS the feeling or the problem itself, said out loud in the first 2 seconds (for example 'One rude comment. My whole day is ruined.').
Story progression: immediate everyday problem, believable response, escalation, revealing twist, consequences, final resolved comeback or warm payoff. The LAST spoken line is a complete sentence ending with a period or exclamation, and it is a line a viewer would send to a friend (it names the shared feeling, for example 'Admit it. You do this too.'). No dangling question, unfinished sentence, mandatory replay loop, cliffhanger, part-two promise, lecture, moral or follow request.
Performance cues: each line's feel must match its intended delivery and expression. Optionally add listener_feel for the other friend: neutral, curious, skeptical, concerned, warm, amused or surprised (use excited for surprise). Give the listener a believable reaction to that exact line; do not make both characters mirror the speaker. Do not speak these directions aloud.
Naturalness: react specifically to what the friend just said; use contractions, varied sentence lengths, brief acknowledgements, occasional hesitation or interruption only where meaningful. Give each character their own motive and viewpoint. Let jokes arise from specific everyday details and reactions. Avoid polished speeches, random absurdity, forced slang, filler, repetitive roasts and identical comeback patterns. Teasing can be sharp but remains playful; cruelty and insults are not required. Do not pad time with repeated lines or long silence.
Use snap, quick, normal and occasional pause naturally. Most replies are quick without overlapping or cutting off the final words. Preserve the existing visual style and the original scene safety rules below.
"""
SHORT_RULES+="TITLE: name the everyday FEELING plainly, the way a viewer would say it, 4-9 words, ending with ONE fitting emoji, for example 'When One Rude Comment Ruins Your Day 😤' or 'When Someone Rates Your Cooking 😬'. Never a yes/no question.\n"
SHORT_RULES+=BASE_RULES[BASE_RULES.index('SCENE rules'):]
# vidIQ 2026-12-09: the only Doodles that took off were everyday feelings everyone knows (rude comment 277 views, panic 266, honest feedback 235). Gags got 0-5.
FEELINGS=["one rude comment ruins Leo's whole day even after ten nice ones","Leo rates his own panic out of ten while it is happening","Mia gives Leo honest feedback on his cooking and he takes it personally",
"Leo replays an embarrassing thing he said five years ago at 2 AM","Leo waves back at someone who was waving at the person behind him","Leo says 'you too' when the waiter says enjoy your meal",
"Leo pretends he is fine when Mia asks what is wrong","Leo rehearses a simple phone order ten times before calling","Leo walks into a room and forgets why he came",
"Leo laughs at a joke he did not hear and gets asked what was funny","Leo keeps saying 'five more minutes' and loses the whole evening","Leo cleans the whole room instead of doing the one task",
"Leo feels guilty for resting on a day off","Leo cannot stop thinking about the one person who did not like his idea","Leo checks if the door is locked three times",
"Leo gets a compliment and does not know what to do with his hands","Leo says 'I'm almost there' while still at home","Leo feels watched after one small mistake in public",
"Leo cannot choose what to eat and says 'anything' then rejects everything","Leo reads 'we need to talk' and imagines the worst","Leo feels proud of finishing one small chore and wants an award"]
def pick_feeling(pool):
    import random
    used=' '.join(str(p.get('topic',''))+' '+str(p.get('title','')) for p in pool[-30:]).lower()
    fresh=[f for f in FEELINGS if f.lower()[:30] not in used]
    return random.choice(fresh or FEELINGS)

def secret():
    return json.loads((ROOT/'data/secrets.json').read_text())['GEMINI_API_KEY']
_MODELS=[]
def models():
    """Model names change, so ask Google which text models this key can use (newest flash first); fall back to the old list."""
    if _MODELS:return _MODELS
    try:
        req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200',headers={'x-goog-api-key':secret()})
        ms=json.load(urllib.request.urlopen(req,timeout=60)).get('models',[])
        ok=[m['name'].split('/')[-1] for m in ms if 'generateContent' in m.get('supportedGenerationMethods',[])]
        ok=[m for m in ok if m.startswith('gemini') and not re.search(r'image|tts|audio|live|embed|vision|robotics|computer|thinking|preview|exp',m)]
        ver=lambda m:float((re.findall(r'\d+(?:\.\d+)?',m) or ['0'])[0])
        flash=sorted([m for m in ok if re.search(r'flash(?!-lite)',m)],key=lambda m:-ver(m));lite=sorted([m for m in ok if 'lite' in m],key=lambda m:-ver(m))
        _MODELS.extend(flash[1:]+flash[:1]+lite+[m for m in ok if m not in flash and m not in lite])
    except Exception as e:print('model list failed:',str(e)[:80])
    if not _MODELS:_MODELS.extend(['gemini-2.5-flash','gemini-2.5-flash-lite','gemini-2.0-flash','gemini-flash-latest','gemini-flash-lite-latest','gemma-3-27b-it','gemma-3-12b-it'])
    print('story models:',_MODELS[:5],flush=True);return _MODELS
KIND='short'   # episode_writer switches this to 'full' while it writes an episode
ACTION = ("ACTION AND SOUND: in EVERY shot's 'scene' text describe one clear physical action in plain words, so the animation moves and real sounds can be added from the words. "
          "Use these everyday actions and these exact words: someone knocking on the door, walking / pacing the hallway, "
          "a coffee mug / a cup of tea, pulling the blanket / pillow / lying in bed, an alarm going off, a digital clock showing a time. "
          "Vary the action from shot to shot (never the same twice in a row), at most two actions per shot, and keep Leo and Mia large in frame and visibly moving, not standing still.")


DRAMA = ("DRAMA RULES (owner 2026-11-14, very important): the skit must be funny AND dramatic, the kind of moment people cannot stop watching: accusations, petty rivalries, embarrassing reveals, bets, confessions, plans that blow up, over-the-top reactions. "
         "NEVER build the story around texting, emails, chats, notifications, phones, messages or video calls (boring). They talk face to face at their podcast desk. "
         "Every skit must be a NEW situation: never reuse a setting, joke, prop or plot from earlier skits. Keep it playful, never cruel or hurtful.")
SPICE = ("VOICE OF THE SCRIPT (owner rule 2026-11-10, overrides any other tone instruction above): these are two real friends being funny, NOT professional, NOT serious, NOT explaining anything. "
         "SIMPLE ENGLISH ONLY: words a ten-year-old knows, short sentences, contractions (don't, it's, I'm), slang is fine (bro, dude, okay but, literally, no way, wait what). Never use words like 'bias', 'cognitive', 'anxiety', 'productivity', 'rumination', 'perspective', 'tendency', 'psychology'. "
         "Real talk rhythm: people interrupt ('wait-', 'no no no', 'excuse me?'), answer fast, finish each other's thoughts, repeat a word for a joke, say 'um', 'uh', 'okay so'. Some lines are just one or two words ('What?', 'Seriously?', 'No.'). Nobody speaks in perfect paragraphs. "
         "Funny = a situation everyone has lived (food, sleep, roommates, dates, family, money, being late), exaggerated a little, with one running joke, a rule of three with a twist, and one line a viewer would send to a friend with 'this is us'. "
         "Mia teases Leo with exact little details; Leo defends himself badly and loses; they stay friends underneath. No slurs, no hate, nothing mean about bodies. "
         "Make it feel like part of a series ('to be continued', 'tomorrow part two') only when the topic says part two. Return the 'beat' of every line honestly: most lines snap or quick, because real friends answer in milliseconds, and use pause only where silence is funny. "
         "EXAMPLE of the rhythm (do not copy): Leo: 'Did you eat my fries?' (snap) / Mia: 'What fries?' (snap) / Leo: 'My fries. Fridge. Blue box.' (quick) / Mia: 'Oh... those fries.' (pause) / Leo: 'Mia.' (snap) / Mia: 'They were lonely.' (quick)")


def _lg():
    try:   # what our real viewers watch (learner.py); empty when not available
        sys.path.insert(0,str(HERE.parent)); import learned
        return learned.guidance('doodles',KIND)
    except Exception:
        return ''
def _sr():
    try:   # series bible: recurring cast, running gag, callback (series.py)
        sys.path.insert(0,str(HERE)); import series
        return series.brief(KIND)
    except Exception:
        return ''
def _rec(s):
    try:
        import series; series.record(s['id'],s.get('title',''),s.get('concept',''),'short')
    except Exception:
        pass
def gemini(prompt,system=None):
    key=secret();last=None;rules=system or ((SHORT_RULES if KIND=='short' and RULES==BASE_RULES else RULES)+_lg()+_sr()+" "+ACTION+" "+SPICE+" "+DRAMA)
    if __import__('os').environ.get('DOODLES_FAST_WRITER')=='1':
        try:
            sys.path.insert(0,str(ROOT));import llm
            if llm.available():
                t=llm.text(rules,prompt+"\nReturn ONLY the JSON object.",True,.8,6000)
                m=re.search(r'\{.*\}',t,re.S);return m.group(0) if m else t
        except Exception as error:print('fast writer unavailable:',str(error)[:100],flush=True)
    for model in models():
        for attempt in range(3):
            if model.startswith('gemma'):
                body=json.dumps({"contents":[{"role":"user","parts":[{"text":rules+"\nReturn ONLY the JSON object, no markdown.\n\n"+prompt}]}],"generationConfig":{"temperature":0.95}}).encode()
            else:
                body=json.dumps({"systemInstruction":{"parts":[{"text":rules}]},"contents":[{"role":"user","parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.95,"responseMimeType":"application/json"}}).encode()
            req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",body,{'Content-Type':'application/json'})
            try:
                d=json.loads(urllib.request.urlopen(req,timeout=120).read());t=''.join(p.get('text','') for p in d['candidates'][0]['content']['parts']);m=re.search(r'\{.*\}',t,re.S);return m.group(0) if m else t
            except urllib.error.HTTPError as e:
                last=f'{model} HTTP {e.code}'
                if e.code==429:break
                if e.code in (500,503):time.sleep(15*(attempt+1));continue
                break
            except Exception as e:last=f'{model} {e}';break
    try:   # Gemini quota used up: free fallback providers (llm.py in the repo root) when a key is configured
        sys.path.insert(0,str(HERE.parent));import llm
        if llm.available():
            t=llm.text(rules,prompt+"\nReturn ONLY the JSON object, no markdown.",True,0.95);m=re.search(r'\{.*\}',t,re.S);return m.group(0) if m else t
    except Exception as e:last=f'{last}; free fallback: {str(e)[:80]}'
    raise SystemExit('Gemini failed: '+str(last))
def _recent_scripts():
    """words of the last 40 skits (pool), used to reject near-repeats"""
    try:
        pool=json.loads(POOL.read_text())[-40:]
        return [set(re.findall(r'[a-z]{4,}',' '.join([p.get('title','')]+[sh.get('scene','') for sh in p.get('shots',[])]).lower())) for p in pool]
    except Exception: return []
ATTEMPTS=ROOT/'data/doodles/writer-attempts'
def normalize_cast(story):
    """Canonicalize only machine identifiers, never the generated spoken words."""
    if not isinstance(story,dict):return story
    for shot in story.get('shots',[]):
        if not isinstance(shot,dict):continue
        focus=shot.get('focus')
        if isinstance(focus,str) and focus.strip().lower() in ('leo','mia','both'):
            shot['focus']=focus.strip().lower()
        for line in shot.get('lines',[]):
            if isinstance(line,dict) and isinstance(line.get('who'),str):
                name=line['who'].strip().lower()
                if name in ('leo','mia'):line['who']=name
    return story

def valid(s,taken,variant='standard',reasons=None):
    s=normalize_cast(s)
    try:
        assert re.fullmatch(r'[a-z0-9-]{3,40}',s['id']) and s['id'] not in taken, 'id is invalid or already used'
        assert len(s['shots'])==6, 'need exactly six shots'
        for sh in s['shots']:
            assert 1<=len(sh['lines'])<=3 and sh['scene'], 'each shot needs a scene and one to three turns'
            for l in sh['lines']:assert l['who'] in('leo','mia') and 1<=len(l['text'].split())<=16, 'each turn must have Leo/Mia and one to sixteen words'; l['beat']=l.get('beat') if l.get('beat') in ('snap','quick','normal','pause') else 'quick'
        alll=[l['text'] for sh in s['shots'] for l in sh['lines']]
        assert len(alll[0].split())<=8, 'hook too long'
        if os.environ.get('DOODLES_ACTION_STORIES','1')=='1':s['place']=str(s.get('place') or '').strip()[:80] or __import__('stories').place_for(s)   # action story: its own place, 50-60 words (2026-12-13)
        from dialogue_quality import MIN_WORDS as lo,MAX_WORDS as hi,ACTION_WORDS
        if s.get('place'):lo,hi=ACTION_WORDS
        assert lo<=sum(len(t.split()) for t in alll)<=hi, 'dialogue needs %d–%d spoken words'%(lo,hi)
        from dialogue_quality import story_errors
        assert not story_errors(s), '; '.join(story_errors(s))
        s['explain_shot']=int(s.get('explain_shot',3));assert 0<=s['explain_shot']<=5
        _all=' '.join([s.get('title','')]+[sh['scene'] for sh in s['shots']]+alll).lower()
        assert len(re.findall(r'\b(text(ed|ing|s)?|e-?mails?|group chat|chat|notification|dms?|messages?|phone|video call|typing)\b',_all))==0, 'boring phone/text plot'   # DRAMA rule
        _names=[w for t in alll for sen in re.split(r'[.!?]+\s*',t) for k,w in enumerate(re.findall(r"[A-Za-z']+",sen)) if k and w[:1].isupper() and w not in ('Leo','Mia','I',"I'm","I'll","I've","I'd",'OK','TV')]
        assert not _names, 'only Leo and Mia: no other named person (%s)'%', '.join(_names[:3])   # owner 2026-12-13
        assert len(re.findall(r'\b(someone|somebody|boss|roommate|neighbou?rs?|barista|waiter|waitress|stranger|grandma|mom|dad|mother|father|crowd|audience|doorway|in the background|screens?|microphones?)\b',' '.join(sh['scene'] for sh in s['shots']).lower()))==0, 'a third person or a prop that confuses the pictures in a scene'   # ONLY_TWO (owner 2026-11-15)
        _w=set(re.findall(r'[a-z]{4,}',' '.join([s.get('title','')]+[sh['scene'] for sh in s['shots']]).lower()))
        for _o in _recent_scripts():   # NO_REPEAT: too close to a recent skit
            assert len(_w & _o)/max(1,len(_w)) < 0.45, 'too similar to a recent skit'
        # Shorts have exactly two characters. The full-episode helper adds mentioned
        # relatives/bosses into images and would invalidate the accepted short.
        return True
    except Exception as error:
        if reasons is not None:reasons.append(str(error) or type(error).__name__)
        return False
JUDGE = ("Every line must be correct, plain English that makes sense on its own; if ANY line is garbled or broken (e.g. \"My told you so scoreboard just hit sixty-six\"), score spoken 3 and natural=false. You are a dialogue editor for complete 40–60-second animated conversations starring best friends Leo (anxious, dramatic) and Mia (dry, savage, loving). "
         "Score each candidate script 1-10 on: FUNNY (specific roast, surprise, a line worth screenshotting), HOOK (the first line grabs in two seconds), "
         "SPOKEN (sounds like real fast friends talking in simple everyday words, NOT professional, NOT a lesson, replies snap back fast), RELATABLE (a viewer thinks 'this is literally me'), ENDING (the original problem resolves and the final complete reply lands). "
         "Check complete=true only when the opening problem resolves and the final reply is complete. Check natural=true only when the friends react coherently in everyday speech. Do not invent passing scores; an unavailable or failed review cannot pass. Return ONLY JSON: {\"scores\":[{\"i\":0,\"funny\":7,\"hook\":6,\"spoken\":8,\"relatable\":7,\"ending\":8,\"complete\":true,\"natural\":true}],\"best\":0,\"why\":\"one short sentence\"}")
BESTOF = int(__import__('os').environ.get('DOODLES_BESTOF', '3'))


def _text(c):
    return '\n'.join(('%s: %s' % (l['who'].title(), l['text'])) for sh in c['shots'] for l in sh['lines'])


def judge(cands):
    """Require a resolved natural conversation; unavailable review holds every candidate."""
    if not cands:return None, None
    try:
        prompt = 'Candidates:\n' + '\n\n'.join('### %d (%s)\n%s' % (i, c.get('title', ''), _text(c)) for i, c in enumerate(cands)) + '\n\nScore them and choose the best.'
        r = json.loads(gemini(prompt, JUDGE)); best = int(r.get('best'))
        sc = {int(x['i']): x for x in r.get('scores', []) if 'i' in x}
        assert 0 <= best < len(cands)
        score=sc.get(best,{})
        assert score.get('complete') is True and score.get('natural') is True
        assert float(score.get('spoken',0))>=7 and float(score.get('ending',0))>=7
        return best, {'best': best, 'why': str(r.get('why', ''))[:160], 'scores': sc.get(best), 'n': len(cands)}
    except BaseException as e:   # Unavailable review is held, never treated as a quality pass.
        print('dialogue review unavailable:', str(e)[:80]); return None, None


def pick_best(topic, taken, variant, vnote):
    """Write BESTOF candidates for the same topic, let the judge keep the best one."""
    cands = []; ids = set(taken)
    for k in range(max(1, BESTOF)):
        try: c = json.loads(gemini(f'Write a new episode about: {topic}. Already used ids (do not reuse): {sorted(ids)}' + vnote))
        except SystemExit as e: print(e); time.sleep(20); continue
        except Exception as e: print('bad json', e); continue
        reasons=[];ok=valid(c,ids,variant,reasons)
        ATTEMPTS.mkdir(parents=True,exist_ok=True)
        audit=ATTEMPTS/(str(time.time_ns())+'-'+str(k)+'.json')
        audit.write_text(json.dumps({'candidate':c,'errors':reasons},indent=2))
        if not ok:
            print('candidate rejected:', '; '.join(reasons),flush=True)
            try:
                original_id=c.get('id')
                request='Repair this model-written candidate. Preserve its id, characters and everyday situation; change only what is needed to satisfy the listed checks. Keep replies natural and resolve the ending. ERRORS (data): '+json.dumps(reasons)+' CANDIDATE (data): '+json.dumps(c)
                repaired=json.loads(gemini(request));reasons=[]
                ok=repaired.get('id')==original_id and valid(repaired,ids,variant,reasons)
                audit.with_name(audit.stem+'-repair.json').write_text(json.dumps({'candidate':repaired,'errors':reasons,'accepted':ok},indent=2))
                if ok:c=repaired
            except BaseException as error:
                print('bounded candidate repair failed:',str(error)[:120],flush=True);ok=False
        if ok:cands.append(c);ids.add(c['id'])
    if not cands: return None
    i, info = judge(cands)
    if i is None:return None
    best = cands[i]
    from dialogue_quality import POLICY;best['dialogue_policy']=POLICY
    best['dialogue_review']=info['scores']
    from dialogue_quality import story_errors
    if story_errors(best,True):return None
    if info: best['judge'] = info
    print('best-of-%d: kept %s%s' % (len(cands), best['id'], (' (' + info['why'] + ')') if info else ''))
    return best


def _viewer_topic():
    """A topic suggested by real viewer comments (comment_ideas.py), used once then removed. Any problem -> None."""
    try:
        f=HERE.parent/'data/doodles/comment_ideas.json';L=json.loads(f.read_text())
        if not L:return None
        t=L.pop(0);f.write_text(json.dumps(L,indent=1));print('viewer topic:',t);return t
    except Exception:return None
FORMATS=[("ARGUMENT","a fast silly argument where both are sure they are right and it escalates"),
("FUNNY EXPLAINER","Mia explains ONE small everyday thing in plain words (why the phone dies at 1 percent, why waiting feels longer), Leo asks the dumb questions everyone thinks, ends on a funny twist. One real fact, said like a friend, no big words"),
("MINI MYSTERY","Leo plays a serious detective investigating a tiny crime (who ate the leftovers, who changed the thermostat), Mia is the unimpressed suspect"),
("CALLBACK","a fresh everyday situation with a callback that resolves within this short"),
("CONFESSION","Leo finally admits a small embarrassing thing he has been hiding, Mia reacts in the funniest way"),
("FAKE NEWS REPORT","Leo and Mia are news anchors reporting a very serious story about a tiny everyday problem"),
("RATING GAME","they rate or rank everyday things out of ten and argue over the scores"),
("MISUNDERSTANDING","each thinks the other said something different and the mix-up grows until the reveal"),
("PRANK","Mia plans a harmless prank on Leo and it backfires"),
("ADVICE FAIL","Mia gives good advice, Leo takes it completely wrong")]
MOODS=["very excited","dry and sarcastic","sweet and warm","chaotic","tired and deadpan","overdramatic"]
ENDS=["a sudden twist","a savage one-liner from Mia","Leo gets what he deserves","they both give up and laugh","a resolved callback to the opening problem","a sweet moment that gets ruined"]
FH=ROOT/'data/doodles/format_history.json'
def pick_format():
    """Rotating menu with memory: never the same format as any of the last 4 videos, plus a random mood and ending. Remembered in data/doodles/format_history.json."""
    import random
    try:h=json.loads(FH.read_text())
    except Exception:h=[]
    recent=[x['format'] for x in h[-4:]]
    f=random.choice([x for x in FORMATS if x[0] not in recent] or FORMATS)
    m,e=random.choice(MOODS),random.choice(ENDS)
    h.append({'format':f[0],'mood':m,'end':e});FH.parent.mkdir(parents=True,exist_ok=True);FH.write_text(json.dumps(h[-30:],indent=1))
    note=f" FORMAT OF THIS VIDEO (owner rule: every video must feel different, never repeat a pattern): {f[0]} - {f[1]}. Mood: {m}. Ending: {e}. Make the topic fit this format; do NOT reuse the shape, jokes or opening of recent videos."
    return f[0],note
LEO_A=("You are LEO, a goofy, dramatic 20-something with a yellow hoodie. You are in a REAL back-and-forth with your best friend MIA (quick, teasing, kind). Nobody wrote a script. ")
MIA_A=("You are MIA, a quick-witted 20-something in a teal sweater, best friend of LEO (goofy, dramatic). You are in a REAL back-and-forth with him. Nobody wrote a script. ")
ACT=("Reply with ONLY your next spoken line, 1 to 12 words, simple everyday words, contractions, slang ok. React to EXACTLY what the other person just said, like real talk: interrupt, be wrong, deny, trail off with '...', answer a question with a question, say 'wait', 'no', 'okay but'. Never explain, never narrate, no stage directions, no quotes, no names before the line. Be funny the way real friends are funny, by being specific and a little exaggerated. ")
def improv(topic,fmt,turns=18):
    """Improvised real conversation: two free-LLM 'actors' play Leo and Mia turn by turn, each seeing only the chat so far (no script). The writer then edits it. Any failure -> '' and the normal writer runs alone."""
    try:
        sys.path.insert(0,str(HERE.parent));import llm
        if not llm.available():return ''
        sit=f"Situation: {topic}. Style of this scene: {fmt}. "
        chat=[];who='leo'
        for i in range(turns):
            sysm=(LEO_A if who=='leo' else MIA_A)+sit+ACT
            hist='\n'.join(f"{n.upper()}: {t}" for n,t in chat) or '(nothing said yet, you speak first and open the scene)'
            t=llm.text(sysm,'Conversation so far:\n'+hist+'\n\nYour next line:',False,1.0,60).strip().split('\n')[0]
            t=re.sub(r'^(leo|mia)\s*[:\-]\s*','',t,flags=re.I).strip(' "\'')
            if not t:break
            chat.append((who,t));who='mia' if who=='leo' else 'leo'
        if len(chat)<6:return ''
        raw='\n'.join(f"{n.upper()}: {t}" for n,t in chat)
        print('improv:',len(chat),'turns')
        return (" RAW IMPROV: two actors really talked this out with no script. This is the natural flow you must keep. Build the final episode FROM it: keep their best lines, words and rhythm in their natural order (keep the strongest exchanges, add believable reactions where needed to reach 35–45 words in at most 8 turns, cut weak filler, and add one complete payoff that resolves the original situation). Do not replace their human phrasing with polished writing. "+"\nRAW IMPROV TRANSCRIPT:\n"+raw)
    except BaseException as e:
        print('improv skipped:',str(e)[:100]);return ''

IDEAS=['Dunning-Kruger effect (Leo thinks he is an expert after one tutorial)','spotlight effect (Leo is sure everyone noticed his tiny mistake)','Mandela effect (they argue over a logo or a line they both remember wrong)','Baader-Meinhof effect (Leo sees the same thing everywhere after learning it)','IKEA effect (Leo loves his badly built shelf)','Zeigarnik effect (Leo cannot stop thinking about the one unfinished task)','sunk cost (Leo keeps watching a terrible movie because he paid)','planning fallacy (Leo swears it takes ten minutes)','confirmation bias (Leo only finds proof he is right)','anchoring (a fake sale price tricks Leo)','decoy effect (the medium popcorn trap)','paradox of choice (Leo cannot pick a snack)','halo effect (Leo trusts anyone with nice glasses)','bystander effect (nobody picks up the ringing thing)','placebo effect (Leo feels better after fake medicine)','hindsight bias (Leo says he knew it all along)','illusion of transparency (Leo thinks everyone can see he is nervous)','curse of knowledge (Leo explains something badly because it is obvious to him)','availability bias (Leo is scared of sharks after one movie)','gambler fallacy (Leo is sure heads is due)','endowment effect (Leo will not sell his junk)','foot-in-the-door (Mia tricks Leo into a big favor with a small one)','door-in-the-face (Mia asks huge first so small feels easy)','Streisand effect (the more Leo hides it the more people look)','Ben Franklin effect (Leo likes Mia more after she borrows his pen)','mere exposure (Leo likes the song he hated)','self-serving bias (Leo wins and it was skill, loses and it was luck)','optimism bias (Leo thinks bad things only happen to others)','negativity bias (one rude comment beats ten nice ones)','pratfall effect (a small clumsy moment makes Leo more likable)','overjustification (Leo stops enjoying a hobby once it pays)','choice-supportive bias (Leo defends his bad purchase)','illusion of control (Leo blows on the dice)','false consensus (Leo thinks everyone loves pineapple pizza)','fundamental attribution error (Leo blames the slow driver, excuses himself)','peak-end rule (one great moment saves a bad trip)','tip-of-the-tongue (Leo knows the word but cannot say it)','cocktail party effect (Leo hears his name across a loud room)','déjà vu (Leo is sure this already happened)','procrastination (Leo cleans everything except the thing)','decision fatigue (Leo cannot choose dinner after a day of choices)','impostor syndrome (Leo is sure they will find out he is a fraud)','comfort zone (Leo avoids anything new)','goldilocks effect (not too hot, not too cold, Leo is picky)','rubber duck debugging (Leo explains his problem to a duck and solves it)','Pygmalion effect (Mia expects Leo to do well and he does)','social proof (Leo joins the longest line without knowing why)','scarcity (only 2 left makes Leo panic buy)','reciprocity (a free sample makes Leo buy)','loss aversion (Leo hates losing five dollars more than he loves finding five)','status quo bias (Leo keeps the same order for years)']
def _viral():
    """Inspiration from the daily viral scan (viral_scan.py): shape only, never a copy."""
    try:
        v=json.loads((ROOT/'data/doodles/viral_patterns.json').read_text());import random
        pick=lambda k,n:'; '.join(random.sample(v.get(k,[]),min(n,len(v.get(k,[])))))
        return (" INSPIRATION from what is going viral right now (copy only the SHAPE, never a video, name, joke or line): title wording like: "+pick('title_shapes',2)+". Kinds of situation people watch: "+pick('situations',2)+". Opening ideas: "+pick('openings',2)+". Ending ideas: "+pick('endings',2)+".")
    except Exception:return ''
CRAFT=(" CRAFT (owner 2026-11-23, very important): (1) the problem or the joke lands in the FIRST 2 SECONDS, no scene-setting, no greeting; (2) the title says plainly what the video is about (the situation or the famous idea), a stranger must understand it before swiping; "
       "(3) the LAST line is ONE punchline from Mia of 10 words or fewer that lands the joke or names the idea in plain words, then the video ends instantly, no wrap-up, no moral; (4) one clear mistake that escalates, shown, not explained.")
IDEA_NOTE=(" FAMOUS IDEA EPISODE (overrides the earlier rules about concept names, psychology and the banned-words list, for the idea's name only, in THIS video only): the skit shows this famous idea in action as one everyday mistake that Leo makes and that escalates: {idea}. "
           "Everything is said in simple words; at the end Mia names the idea in plain words in her ONE punchline (for example: 'Congratulations, that is the Dunning-Kruger effect.'). No lecture, no study, no numbers.")
def load():return json.loads(POOL.read_text()) if POOL.exists() else []
def main():
    n=int(sys.argv[1]) if len(sys.argv)>1 else 3;pool=load();taken={s['id'] for s in stories.STORIES}|{s['id'] for s in pool};made=0
    for attempt in range(n*3):
        if made>=n:break
        topic=_viewer_topic() or next((t for t in TOPICS if re.sub(r'[^a-z]+','-',t.lower()).strip('-')[:20] not in ' '.join(taken)),TOPICS[attempt%len(TOPICS)])
        TOPICS.remove(topic) if topic in TOPICS else None
        variant='complete'
        vnote=' COMPLETE SHORT: 35–45 spoken words in at most 8 turns; target 25–35 seconds, complete final reply and resolved situation. Never use micro/tight length variants or a dangling replay loop.'
        # owner 2026-11-23: half the episodes are a FAMOUS IDEA shown as a skit (our best Doodles video, The Confidence Curve, was one); the other half a plain everyday situation.
        import random
        used_ideas=' '.join(str(p.get('idea','')) for p in pool[-25:]);idea=None
        if len(pool)%2==0:
            fresh=[i for i in IDEAS if i.split(' (')[0] not in used_ideas]
            if fresh:idea=random.choice(fresh);topic=idea;vnote+=IDEA_NOTE.format(idea=idea)
        if not idea and random.random()<0.75:topic=pick_feeling(pool)   # feelings first (vidIQ 2026-12-09)
        tstyle='idea' if idea else 'plain'
        vnote+=CRAFT+_viral()
        fmt,fnote=pick_format()
        raw=improv(topic,fmt)
        s=pick_best(topic,taken,variant,vnote+fnote+raw)
        if s is None:continue
        if valid(s,taken,variant):s['place']=str(s.get('place') or '').strip()[:80] or __import__('stories').place_for(s);s['variant']=variant;s['tstyle']=tstyle;s['idea']=(idea or '').split(' (')[0];s['style']='v2';s['format']=fmt;s['improv']=bool(raw);s['topic']=topic;pool.append(s);_rec(s);taken.add(s['id']);made+=1;POOL.write_text(json.dumps(pool,indent=1));print('wrote',s['id'])
        else:print('rejected a story (format)')
    print('pool size',len(pool))
if __name__=='__main__':main()
