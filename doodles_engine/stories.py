import re
"""Original AnimationDoodles Shorts: Leo (overthinker) and Mia (dry, kind, blunt) explain one pop-psychology idea.
Each story is 6 shots / ~35-45 s. Keep claims soft ('can', 'often'); no invented statistics. Props only, no text in pictures."""
OUTFITS=[("mustard-yellow hoodie","teal sweater"),("navy crewneck sweater","cream cable-knit cardigan"),("olive-green flannel shirt","burgundy turtleneck"),
         ("grey zip-up hoodie","lavender knit sweater"),("white t-shirt under a denim jacket","coral sweatshirt"),("maroon polo shirt","denim jacket over a white t-shirt"),
         ("black turtleneck","emerald-green blouse"),("light-blue button-up shirt with rolled sleeves","mustard-yellow cardigan")]
_LOOK=("Same two characters (same faces and hairstyles) and the same polished Pixar-style 3D animated look as the reference picture, but wearing NEW outfits: "
      "Leo (curly dark hair, young man) wears a %s, Mia (short dark bob, young woman) wears a %s. "
      "PODCAST SET (owner 2026-11-14): Leo and Mia sit side by side at a cozy podcast desk, warm studio lights and a soft background. "
      "MICROPHONES (owner 2026-11-15): both wear over-ear headphones and EACH has exactly ONE studio microphone on a boom arm, held at chin level BELOW the mouth and angled from the side, never in front of the lips or covering any part of the face: exactly two microphones in the whole picture, one for Leo and one for Mia, Mia's microphone always visible, no extra or spare microphones, no microphone on the desk. "
      "ONLY Leo and Mia are in the picture: no third person anywhere, not in the background, not in a doorway, not in a reflection. "
      "MEDIUM TWO-SHOT from the chest up: Leo sits on the LEFT and Mia on the RIGHT, side by side, EQUAL size, each head fully inside the picture with clear space around it and the gap between them in the centre; never a close-up of one character and never cut off by the edge of the picture. Warm cinematic lighting, expressive faces, no text, no letters, no logos. ")
def look_for(key=''):
    """OUTFIT_ROTATION (owner 2026-11-15): new clothes in every video (same faces). The outfit is chosen from the story id so a story always keeps its own outfit."""
    import zlib
    return _LOOK%OUTFITS[zlib.crc32(str(key).encode())%len(OUTFITS)]
SETS=["a cozy living-room podcast corner with warm lamps, bookshelves and green plants",
      "a professional recording studio with acoustic foam panels, soft purple and teal lights and a window with city lights at night",
      "a brick-wall loft studio with hanging bulbs, a record shelf and a big plant",
      "a bright modern studio with pale wood panels, a large window with soft daylight and a few books",
      "a retro basement studio with wood paneling, a warm orange lamp, vinyl records and a comfy armchair behind them"]
def set_for(key=''):
    """ONE_SET (owner 2026-11-15): one podcast room per video (different from video to video); the camera, not the background, changes."""
    import zlib
    return SETS[zlib.crc32(('set' + str(key)).encode()) % len(SETS)]
ACTION_SETS=["a bright home kitchen with fruit bowls, pots and a fridge covered in magnets","a sunny city park with trees, a bench and a path",
 "a busy supermarket aisle with colorful shelves","a small home gym with mats, dumbbells and a mirror","a cozy living room with a sofa, cushions and a TV",
 "a backyard with a grill, string lights and a lawn","a small office with desks, plants and a coffee machine","a sunny beach with sand, umbrellas and waves",
 "a laundry room with a washing machine and a pile of clothes","a hallway of an apartment building with doors and a doormat"]
def action_look_for(sid):
    """Action stories (2026-12-13): same faces and outfits, but no podcast desk, headphones or microphones, and standing, not sitting.
    The first action video still showed headphones and mic stands in a hallway because the podcast look was used."""
    import re as _re
    t=look_for(sid)
    t=_re.sub(r'PODCAST SET \(owner 2026-11-14\):.*?background\. ','',t)
    t=_re.sub(r'MICROPHONES \(owner 2026-11-15\):.*?no microphone on the desk\. ','',t)
    t=_re.sub(r'MEDIUM TWO-SHOT from the chest up:.*?edge of the picture\. ','',t)
    return t+' No headphones, no microphones, no desk.'
def place_for(st):
    """TALK (owner 2026-12-12): no podcast set. The story's own place, else an everyday place picked from the story id."""
    import zlib
    p=str((st or {}).get('place') or '').strip()
    return p if p else ACTION_SETS[zlib.crc32(('place'+str((st or {}).get('id',''))).encode())%len(ACTION_SETS)]
LOOK=look_for('')
def S(scene,*lines,focus='both',mood=None):
    return {'scene':scene,'lines':[{'who':w,'text':t,'feel':f} for w,f,t in lines],'focus':focus}
STORIES=[
{'id':'planning-fallacy','title':'The Planning Fallacy','concept':'PLANNING FALLACY','mood':'curious',
 'insight':'We picture the best case and forget the speed bumps.',
 'caption':'Why does everything take longer than you plan? Leo and Mia explain the planning fallacy.',
 'shots':[
  S("Cozy home office. Leo sits at a desk piled with paperwork, confidently pointing at a small sticky note. Mia stands beside him, arms crossed, one eyebrow raised, looking at the camera.",
    ('leo','confident',"Taxes? Easy. One hour, tops."),('mia','deadpan',"That's what you said last year.")),
  S("Same office. A wall calendar with one date circled in red. Leo scratches his head, sheepish. Mia holds up three fingers.",
    ('mia','deadpan',"Three days, Leo. Three."),('leo','sheepish',"Last year was different. There was... unexpected paperwork.")),
  S("Leo digs through an overflowing desk drawer, papers flying everywhere, worried wide eyes, lips pressed together. Mia watches calmly with a mug.",
    ('leo','panicked',"Why do I own forty receipts for one sandwich?!"),('mia','deadpan',"Because you never throw anything away.")),
  S("Night. The clock on the wall shows late hours. Leo is exhausted with his head resting on the keyboard. Mia hands him a coffee, amused.",
    ('mia','warm',"It's two in the morning. Your one hour is long gone."),('leo','tired',"Time is a liar.")),
  S("Mia stands at a whiteboard covered in scribbles and one big red circle, calm friendly smile with lips closed, one hand gesturing. Leo listens, chin on his hand.",
    ('mia','excited',"It's called the planning fallacy. We imagine the best case and forget the speed bumps.")),
  S("Bright morning. Leo holds a checklist hopefully, Mia smiles with a snack in her hand.",
    ('leo','hopeful',"So next time I plan for... longer?"),('mia','warm',"Double it. Then add a snack."))]},
{'id':'spotlight-effect','title':'The Spotlight Effect','concept':'SPOTLIGHT EFFECT','mood':'warm',
 'insight':'We think people notice our flaws far more than they really do.',
 'caption':'Everyone is staring at your mismatched socks... or are they? The spotlight effect, explained.',
 'shots':[
  S("A busy sunny cafe. Leo hunches at a small table, tugging his jeans up, showing one red sock and one blue sock, mortified. Mia sits across from him sipping a drink.",
    ('leo','panicked',"Mia. Everyone is staring at my socks."),('mia','deadpan',"Nobody is looking at your socks.")),
  S("Close view inside the cafe: Leo glances nervously around at other customers who are all busy with phones and books, none looking at him.",
    ('leo','anxious',"That man glanced at me. He knows."),('mia','deadpan',"He is looking at his sandwich.")),
  S("Leo slides lower in his chair and hides behind a menu, eyes peeking over the top. Mia leans in, unbothered.",
    ('leo','dramatic',"I'm going to live here now. Under this table."),('mia','amused',"You are being so dramatic.")),
  S("Mia pulls her own sleeve up proudly: she is wearing two different earrings, one star, one moon. She looks smug and delighted.",
    ('mia','smug',"I wore two different earrings today."),('leo','surprised',"You did? I didn't notice at all!")),
  S("Leo's eyes widen as he realizes, lowering the menu, hand on his cheek. Soft warm cafe light.",
    ('leo','realizing',"Oh. Nobody noticed yours either."),('mia','excited',"That's the spotlight effect. We feel watched far more than we really are.")),
  S("Leo sits up straight, proudly showing off his mismatched socks with a big grin. Mia laughs, raising her cup.",
    ('leo','confident',"Then these socks are a statement."),('mia','warm',"They really are."))]},
{'id':'sunk-cost-soup','title':'The Sunk Cost Soup','concept':'SUNK COST FALLACY','mood':'curious',
 'insight':'Money already spent should not decide what you do next.',
 'caption':'Why do we finish things we hate just because we paid? The sunk cost fallacy, with soup.',
 'shots':[
  S("A small restaurant table in warm light. Leo stares miserably at a bowl of strange murky soup with a spoon, face scrunched. Mia sits opposite him, watching.",
    ('leo','grim',"This soup is terrible."),('mia','curious',"So stop eating it.")),
  S("Leo holds his spoon up like a brave soldier, determined and miserable. Mia tilts her head, confused.",
    ('leo','determined',"I can't. I paid twelve dollars for it."),('mia','deadpan',"And now you're paying with your taste buds too.")),
  S("Leo forces down a spoonful, eyes watering, a tiny tear. Mia holds her hand to her forehead.",
    ('leo','strained',"It's fine. It's... character building."),('mia','amused',"Leo, the money is gone either way.")),
  S("Mia leans across the table gently moving the bowl aside, friendly and logical, like a teacher. Leo watches with sad puppy eyes.",
    ('mia','warm',"That's the sunk cost fallacy. We keep going because of what we already spent."),('mia','excited',"But the past cost shouldn't decide the next bite.")),
  S("Leo slowly pushes the bowl away, relieved, shoulders relaxing. Mia gives a proud thumbs up.",
    ('leo','relieved',"So I'm allowed to quit the soup."),('mia','warm',"You are allowed to quit the soup.")),
  S("Both of them happily share a plate of warm crispy fries now. Leo smiles, Mia steals a fry.",
    ('leo','happy',"Best twelve dollars I never got back."),('mia','amused',"Growth."))]},
{'id':'zeigarnik-tabs','title':'Why Your Brain Keeps Tabs Open','concept':'ZEIGARNIK EFFECT','mood':'mysterious',
 'insight':'Unfinished tasks keep tugging at the mind. Writing a plan can quiet them.',
 'caption':'Why can’t you relax with unfinished tasks? The Zeigarnik effect, explained by Leo and Mia.',
 'shots':[
  S("A cozy living room at night. Leo lies on the couch wide awake staring at the ceiling, a laptop glowing beside him. Mia stands nearby in pajamas holding a mug, concerned.",
    ('mia','warm',"Why are you awake?"),('leo','anxious',"I have twenty-seven things I haven't finished.")),
  S("Leo sits up clutching a pillow, thought bubbles of tiny floating icons like envelopes, checkmarks and clocks swirling around his head. Mia watches.",
    ('leo','panicked',"They keep floating around my head like tiny angry bees."),('mia','deadpan',"Of course they do.")),
  S("Mia sits beside him on the couch explaining kindly, gesturing with one hand. Leo listens wide-eyed.",
    ('mia','excited',"It's the Zeigarnik effect. Unfinished tasks tend to nag at your mind."),('leo','curious',"So my brain is being a needy roommate?")),
  S("Mia hands Leo a small notepad and pen; Leo looks surprised and suspicious.",
    ('mia','warm',"Write the plan down. Just when you'll do each one."),('leo','skeptical',"That's it? A notepad?")),
  S("Leo writes quickly on the notepad with a tongue-out concentration, a calm smile slowly growing. The room feels calmer and warmer.",
    ('leo','surprised',"Huh. It's quieter in here."),('mia','smug',"Your brain just needed to know you had a plan.")),
  S("Leo yawns happily, curled on the couch under a blanket, Mia tucks the notepad on the table and switches the lamp off.",
    ('leo','sleepy',"Goodnight, tiny angry bees."),('mia','warm',"Goodnight, Leo."))]},
{'id':'choice-overload','title':'Choice Overload Cereal','concept':'CHOICE OVERLOAD','mood':'curious',
 'insight':'Too many options can freeze us. Fewer choices make deciding easier.',
 'caption':'Why does choosing feel so hard? Choice overload, explained with a very long cereal aisle.',
 'shots':[
  S("A bright grocery store cereal aisle with colorful boxes stretching endlessly. Leo stands frozen in front of the shelves, hands on his head. Mia stands next to him holding a shopping basket.",
    ('mia','warm',"Leo, it's cereal. Pick one."),('leo','panicked',"There are two hundred of them!")),
  S("Leo holds two different cereal boxes, one in each hand, comparing them with an intense, sweaty stare. Mia checks her watch.",
    ('leo','anxious',"This one has crunch. This one has regret... I mean, honey."),('mia','deadpan',"We have been here twenty minutes.")),
  S("Leo slowly sinks to the floor sitting cross-legged in the aisle with a box on each knee, defeated. Mia kneels beside him.",
    ('leo','dramatic',"I'll just live here. I'll become part of the aisle."),('mia','amused',"You're doing the thing again.")),
  S("Mia kneels with a gentle smile explaining, holding up two fingers. Leo looks up at her hopefully.",
    ('mia','excited',"It's choice overload. When there are too many options, deciding gets harder."),('mia','warm',"So make it smaller. Pick between two.")),
  S("Leo stands holding just two boxes, relaxed now and confident. Mia gives an encouraging nod.",
    ('leo','confident',"Two boxes. Left or right."),('mia','warm',"Trust your gut.")),
  S("Walking away from the shelves, Leo happily hugs one cereal box. Mia pushes the cart, amused.",
    ('leo','happy',"I chose it. I chose the little crunchy guy."),('mia','amused',"Proud of you."))]},
{'id':'parkinsons-law','title':"Parkinson's Law",'concept':"PARKINSON'S LAW",'mood':'reflective',
 'insight':'Work tends to expand to fill the time you give it.',
 'caption':"Why does a one-hour task take all week? Parkinson's law, explained by Leo and Mia.",
 'shots':[
  S("A sunny kitchen. Leo sits at the table with a laptop, relaxed, a cup of tea steaming. Mia walks in with a bowl of fruit, surprised to see him so calm.",
    ('mia','curious',"Didn't you have two emails to write?"),('leo','confident',"I have all week. Zero stress.")),
  S("Leo tidies his workspace obsessively, lining up pens and tilting the laptop, very serious. Mia watches with her chin in her hand.",
    ('leo','serious',"First I must organize my pens by feeling."),('mia','deadpan',"By feeling.")),
  S("Leo stares at the screen, typing one word and deleting it, comically focused. Mia peeks over his shoulder.",
    ('leo','dramatic',"Dear... no. Hello... no. Greetings?"),('mia','amused',"It's two sentences, Leo.")),
  S("The kitchen window shows evening light. The calendar on the wall has most days crossed off. Leo is sweating in front of the same laptop. Mia leans on the counter.",
    ('leo','panicked',"It's due tomorrow and somehow I'm just starting."),('mia','deadpan',"A week for two emails.")),
  S("Mia explains with a gentle smile, tapping a stopwatch on the table. Leo listens with wide eyes.",
    ('mia','excited',"That's Parkinson's law. Work tends to expand to fill the time you give it."),('mia','warm',"Give it less time and it shrinks.")),
  S("Leo starts the stopwatch with a determined grin, fingers flying across the keyboard. Mia holds her tea and smiles.",
    ('leo','confident',"Ten minutes. Starting now."),('mia','warm',"That's the spirit."))]},
]


# --- show the people they talk about (2026-11-05) ---
PEOPLE=[('boss','a stern boss in a grey suit holding a coffee mug'),('barista','a tired barista in a green apron'),('ex','a smug-looking ex in a stylish jacket'),
 ('neighbour','a grumpy neighbour in a bathrobe'),('neighbor','a grumpy neighbor in a bathrobe'),('mom','a worried mom in a cardigan'),('mother','a worried mother in a cardigan'),
 ('dad','a proud dad in a polo shirt'),('waiter','a polite waiter with a towel on his arm'),('waitress','a busy waitress with a tray'),('coworker','a nosy coworker with a lanyard'),
 ('colleague','a nosy colleague with a lanyard'),('landlord','a suspicious landlord with a clipboard'),('date','a nervous date in a nice shirt'),('teacher','a strict teacher with glasses'),
 ('doctor','a calm doctor in a white coat'),('manager','a stern manager with a clipboard'),('intern','a wide-eyed intern with a huge stack of papers'),('roommate','a sleepy roommate in pyjamas'),
 ('cashier','a bored cashier at a till'),('driver','a impatient driver leaning on a car horn'),('stranger','a curious stranger watching from a bench'),('crowd','a small crowd of curious onlookers'),
 ('grandma','a smiling grandma with a knitted scarf'),('cousin','a loud cousin in a party hat'),('kyle','')]
def show_people(story):
    """If a line mentions a person (boss, barista, ex...), make sure that shot's picture text shows them in the background. Returns number of additions."""
    n=0
    for sh in story.get('shots',[]):
        txt=' '.join(l.get('text','') for l in sh.get('lines',[])).lower()
        sc=sh.get('scene','')
        for w,desc in PEOPLE:
            if not desc:continue
            if re.search(r'\b'+w+r's?\b',txt) and not re.search(r'\b'+w+r's?\b',sc.lower()):
                sh['scene']=sc=sc.rstrip(' .')+'. In the background, clearly visible and drawn in the same style, stands '+desc+' (the person being talked about), smaller than Leo and Mia and at the edge of the frame, never blocking their faces.'
                n+=1;break
    return n
