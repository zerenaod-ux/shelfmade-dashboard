"""VIRAL-PATTERN STORIES for Doodles (Ideas station, owner 2026-12-20 10:01 PM CT).

Owner: Doodles' own views are too thin to pick stories from (93 videos, channel median 4 views, most families 1 to 4
videos on 2026-12-20). Take what works in other channels' viral kids/story Shorts and make our own, better and more
creative. These stories take ONLY the pattern (the situation type, the shape of the twist, the feeling, the pacing) from
the viral Shorts named in viral_bank.PATTERNS. No script, character, joke, name, picture or sound of the source is used;
every situation, line and twist below is written new for Leo and Mia.

Same format and rules as the hand-written bank (systems/doodles/stations/build/storybook/bank.py): a want, a plan, a fail,
a twist; every line is something ONE still can show; every lasting change (open drawers, scattered apples, the donut box,
an open window) is repeated in every later picture. Written full length (about 22 lines, 115 to 125 words, the same as the
expanded bank stories), so no MORE beats are needed. daily.py uses these first while viral_bank.viral_leads() is true.
Add more at the end; never reorder (history is kept by id).

ACT RULE (learned 2026-12-21 from v-keys builds 2d88 and d18b): never name either character's clothes in an act.
daily.py already appends "Leo keeps wearing ... and Mia keeps wearing ..." to every act; naming a jacket again in a line
where Mia acts made the image editor put Mia in Leo's jacket twice. One clear action per act; a reveal names who holds
what, where, and that it is clearly visible."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build' / 'storybook'))
from bank import S, KEEP  # noqa: E402  same story shape as the hand-written bank

D = 'Drawers open, apples scattered on the counter.'

STORIES = [
    # Pattern P1 "the search for a lost thing goes wrong" (source: 11.7M-view kids animation Short, see viral_bank.PATTERNS)
    S('v-keys', 'He Found His Keys. Then Checked His Pocket \U0001F511 | Leo & Mia', 'a small home kitchen', 'brown leather jacket', 'black turtleneck',
      'A small bright apartment kitchen. A tall white fridge with a CLOSED door stands in the middle of the back wall, fully visible between and behind '
      'Leo and Mia. Beside them is a counter with closed drawers and a fruit bowl full of red apples. Leo and Mia stand side by side facing the camera, '
      'waist-up. Leo wears his brown jacket open. Mia wears a black turtleneck and holds a coffee mug.',
      'He was late. The keys were somewhere. So was the milk.\nWhere is the strangest place you found your keys?\n#AnimationDoodles #LeoAndMia #Shorts #Funny #Relatable',
      [('Leo was late. Very late.', None, 'push'),
       ('Only one problem. His car keys.', 'Leo pats his jacket pockets with both hands, panicked wide eyes. Mia sips from her coffee mug calmly.', 'pushleo'),
       ('Not in his jacket.', 'Leo holds his jacket open with both hands and looks inside, horrified. Mia sips coffee.', 'still'),
       ('Not on the counter.', 'Leo sweeps both hands over the counter; the fruit bowl is tipped over and red apples roll across the counter. Mia sips coffee.', 'pushleo'),
       ('Not in any drawer.', 'Every kitchen drawer is pulled open with spoons and forks spilling out. Red apples are scattered on the counter. Leo digs through a drawer with both arms. Mia sips coffee.', 'still'),
       ('He checked the drawers again. Louder.', 'Leo shakes an open drawer with both hands, forks flying out, angry face. ' + D + ' Mia covers one ear, holding her mug.', 'faces'),
       ('Mia asked, "Did you check the fridge?"', 'Mia points at the closed fridge with her coffee mug, calm. Leo stares at her as if she is crazy. ' + D, 'pushmia'),
       ('Leo laughed. Who keeps keys in a fridge?', 'Leo laughs with his head thrown back and his hands on his belly. Mia sips coffee with a flat face. ' + D, 'faces'),
       ('He checked the sink. And the trash.', 'Leo leans deep into the open trash bin with only his legs and back showing. ' + D + ' Mia sips coffee, unimpressed.', 'pull'),
       ('He checked under the fruit bowl.', 'Leo lifts the empty fruit bowl and squints under it. ' + D + ' Mia sips coffee.', 'still'),
       ('Then inside an apple. Somehow.', 'Leo holds a red apple up to one eye, inspecting it like a detective. ' + D + ' Mia covers her face with her free hand.', 'pushleo'),
       ('Mia opened the fridge.', 'The tall white fridge behind them now stands WIDE OPEN, its door swung out and its lit shelves showing butter and eggs. Mia holds the fridge door handle with one hand and her coffee mug with the other. Leo turns to look. ' + D, 'pull'),
       ('There they were. Next to the butter.', 'Mia holds a ring of silver car keys high above her head in her raised right hand, triumphant. Leo stares up at the keys with his jaw dropped and empty hands. The fridge behind them stands wide open. ' + D, 'still'),
       ('Leo had never been so happy to be wrong.', 'Leo hugs the car keys to his chest with happy tears in his eyes. Mia raises her coffee mug in a small toast. The fridge behind them stands wide open. ' + D, 'faces'),
       ('Cold keys. Very cold.', 'Leo holds the car keys at arm\'s length, the keys white with frost, and hugs himself with his other arm, shivering. Mia smirks, holding her mug. The fridge behind them stands wide open. ' + D, 'pushleo'),
       ('Then Leo had a thought.', 'Leo frowns at the frosty keys in his hand, one finger raised, thinking hard. Mia sips coffee. The fridge behind them stands wide open. ' + D, 'still'),
       ('If the keys were in the fridge...', 'Leo and Mia both turn their heads to look back at the wide open fridge behind them. ' + D, 'pull'),
       ('...where was the milk?', 'Inside the wide open fridge behind them, the middle shelf is completely EMPTY and brightly lit, nothing on it. Leo and Mia both look back at that empty shelf, worried. ' + D, 'still'),
       ('Mia pointed at his jacket.', 'A white milk carton sticks halfway out of Leo\'s jacket pocket, big and clearly visible. Mia points at the milk carton with one finger, eyebrows raised. Leo looks down at it, surprised. The fridge behind them stands wide open. ' + D, 'pushmia'),
       ('A whole carton of milk.', 'Leo pulls a white milk carton out of his jacket pocket, wide-eyed, the car keys in his other hand. Mia covers her mouth, laughing, holding her mug. The fridge behind them stands wide open. ' + D, 'push'),
       ('Warm milk. Very warm.', 'Leo holds the milk carton at arm\'s length with a disgusted face, the car keys in his other hand. Mia laughs, holding her mug. The fridge behind them stands wide open. ' + D, 'faces'),
       ('And now he was even later.', 'Both stand side by side facing the camera with flat faces: Leo holds the milk carton and the car keys, Mia holds her mug. The fridge door is open. ' + D, 'pull')]),

    # Pattern P2 "can't decide on a simple choice" (source: 10.3M-view kids animation Short)
    # 2026-12-21: punchline acts spell out the plain donut (no frosting, no sprinkles) and whose hands hold the box: two builds
    # drew Leo with the PINK donut on 'Plain.' and Leo holding the box on "Mia's arms started to shake".
    # 2026-12-22: the title was 'Ten Minutes to Choose One Donut'. It broke the How/Why title rule, so the review job
    # rewrote it WITHOUT the story and wrote 'How she takes forever to choose' (card 748): wrong person, lower case.
    S('v-donut', 'Why One Donut Took Him Ten Minutes \U0001F369 | Leo & Mia', 'a bakery shop window', 'mustard-yellow hoodie and jeans', 'pink cardigan',
      'A cozy bakery with warm light. Leo and Mia stand side by side facing the camera, waist-up, behind a low glass display case full of colorful donuts: '
      'pink frosted, chocolate, rainbow sprinkles and plain glazed. Mia holds a small purse.',
      'One donut. How hard can it be?\nWhat donut do you ALWAYS pick?\n#AnimationDoodles #LeoAndMia #Shorts #Donuts #Relatable',
      [('One donut. That was the plan.', None, 'push'),
       ('Leo looked at the pink one.', 'Leo leans over the glass case, staring at a pink frosted donut with sparkling eyes. Mia holds her purse.', 'pushleo'),
       ('Then the chocolate one.', 'Leo leans the other way, staring at a chocolate donut with his mouth open. Mia holds her purse, patient.', 'still'),
       ('Then the one with sprinkles.', 'Leo points at a rainbow sprinkle donut, amazed. Mia glances at her wristwatch.', 'pushleo'),
       ('He asked the donuts for a sign. Nothing.', 'Leo stares hard at the donuts in the glass case with narrowed eyes, waiting. Mia stares at Leo.', 'still'),
       ('He asked Mia for help.', 'Leo turns to Mia with both palms up and a desperate face. Mia raises one eyebrow.', 'faces'),
       ('Mia said, "Pick one."', 'Mia points firmly down at the glass case with a flat face. Leo holds his head in both hands.', 'pushmia'),
       ('He could not.', 'Leo squeezes his eyes shut and pulls at his curly hair with both hands. Mia sighs.', 'still'),
       ('Five minutes passed.', 'Leo rests his chin on top of the glass case, staring at the donuts. Mia leans on the case with her chin in her hand, bored.', 'pull'),
       ('He closed his eyes and pointed. Then peeked.', 'Leo points one straight arm down at the donuts in the glass case, his face turned away, one eye squeezed shut and the other eye peeking open. Mia shakes her head slowly.', 'pushleo'),
       ('He made a list.', 'Leo scribbles on a small notepad with a pencil, thinking hard. Mia stares at the ceiling.', 'pushleo'),
       ('Pros. Cons. Sprinkles.', 'Leo holds up the small notepad covered in scribbles and arrows with a very serious face. Mia rubs her forehead.', 'faces'),
       ('Ten minutes. Mia had seen enough.', 'Mia stands with her hands on her hips and a determined face. Leo looks at her over his notepad.', 'pushmia'),
       ('She bought the whole tray.', 'Mia holds a big open pink box full of every kind of donut, smiling. Leo stares at it with sparkling eyes.', 'push'),
       ('Every flavor. Problem solved.', 'Mia holds the open box of donuts out to Leo. Leo reaches toward it with both hands, overjoyed.', 'faces'),
       ('Leo looked at every single one.', 'Leo leans over the open donut box Mia holds, squinting, one finger on his chin.', 'pushleo'),
       ('He sniffed the chocolate one. Twice.', 'Leo sniffs a chocolate donut in the open box with his eyes closed. Mia holds the box with a tight, patient smile.', 'faces'),
       ('Again.', 'Leo still squints over the open donut box, now on tiptoe. Mia\'s smile freezes, holding the box.', 'still'),
       ('Mia\'s arms started to shake.', 'Mia alone holds the heavy open pink donut box in both of her own hands, her arms shaking, a strained face. Leo holds nothing: his empty hand only hovers over the donuts, undecided.', 'pushmia'),
       # 2026-12-22 (build 20261222-6f59): this act said only "lifts one donut", the picture showed a CHOCOLATE donut, and the
       # next line is "Plain." The hand now stays inside the box, so no donut is shown before the reveal.
       ('Finally, he chose.', 'Leo reaches one hand deep into the open pink box with great ceremony, eyes closed, proud; his hand is inside the box and holds nothing yet. Mia holds the open pink box, relieved.', 'push'),
       ('Plain. The same one as always.', 'Leo holds up a plain golden-brown glazed donut with no frosting and no sprinkles and beams. Mia stares at it with her jaw dropped, holding the open pink box of colorful donuts.', 'pushleo'),
       ('Mia took the sprinkles one.', 'Mia bites a pink-frosted donut covered in rainbow sprinkles, very satisfied, holding the open pink box. Leo happily bites a plain golden-brown glazed donut with no frosting and no sprinkles.', 'faces'),
       ('Leo stopped chewing.', 'Leo freezes mid-chew and stares at Mia\'s pink sprinkle donut with longing eyes; in his own hand he holds his bitten plain golden-brown glazed donut with no frosting and no sprinkles. Mia chews happily, holding the pink box.', 'pushleo'),
       ('"Next time," he said. "Sprinkles."', 'Leo raises one finger with a serious promise face, holding his bitten plain golden-brown glazed donut with no frosting and no sprinkles. Mia rolls her eyes, smiling, holding the open pink box.', 'faces'),
       ('He has said that for six years.', 'Both stand side by side facing the camera: Leo smiles holding a plain golden-brown glazed donut with no frosting and no sprinkles, Mia gives the camera a flat knowing look, holding the open pink box. No words or letters anywhere in the picture.', 'pull')]),

    # Pattern P3 "the calm friend in the middle of chaos", with a role swap twist (source: 8.1M-view Short)
    S('v-spider', 'Mia Fears Nothing. Almost Nothing \U0001F577\uFE0F | Leo & Mia', 'a living room sofa', 'blue pajamas', 'teal sweater and jeans',
      'A cozy living room in the evening. Leo and Mia sit side by side on a sofa facing the camera, with a window behind the sofa. Mia reads an open book. '
      'An empty drinking glass stands on a small table beside Mia. A black spider the size of a cookie, clearly visible, sits on the sofa armrest next to Leo.',
      'One of them is scared of spiders. The other is scared of something much smaller.\nWhich one are you?\n#AnimationDoodles #LeoAndMia #Shorts #Funny #Spider',
      [('Quiet evening. Then Leo saw it.', None, 'push'),
       ('A spider. On his armrest.', 'Leo stares at the small black spider on the armrest next to him, frozen with huge eyes. Mia reads her book calmly.', 'pushleo'),
       ('Leo did not scream.', 'Leo presses both hands over his own mouth, eyes huge, staring at the spider on the armrest. Mia turns a page.', 'still'),
       ('He climbed the sofa instead.', 'Leo stands on the sofa cushions with shaking knees, pointing down at the spider on the armrest. Mia reads calmly.', 'pull'),
       ('The spider did not move. Neither did Leo.', 'Leo stands frozen on the sofa cushions, staring down at the spider on the armrest. The spider sits still. Mia turns a page.', 'push'),
       ('He grabbed a pillow. For protection.', 'Leo stands on the sofa holding a sofa pillow up like a shield, terrified. Mia reads calmly. The spider sits on the armrest.', 'still'),
       ('"Mia," he whispered. "Do something."', 'Leo whispers toward Mia from behind his pillow shield with desperate eyes, standing on the sofa. Mia lowers her book a little.', 'faces'),
       ('Mia did not even look up.', 'Mia keeps reading her book with a calm face. Leo hides behind the pillow, standing on the sofa, shaking.', 'pushmia'),
       ('She picked up the empty glass.', 'Mia holds the empty drinking glass in one hand and her book in the other, eyes still on the book. Leo peeks over his pillow, standing on the sofa.', 'still'),
       ('One move. Spider in the glass.', 'Mia holds the glass upside down on the armrest with the small black spider inside it, eyes still on her book. Leo peeks over his pillow, amazed.', 'push'),
       ('She opened the window. Bye, spider.', 'Mia holds the glass out of the open window behind the sofa, calm. Leo peeks over his pillow from the top of the sofa, jaw dropped.', 'still'),
       ('Back to her book. Ten seconds.', 'Mia sits reading her book again, calm, the empty glass back on the small table and the window open. Leo still stands on the sofa holding his pillow, staring at her.', 'faces'),
       ('"You fear nothing," Leo said.', 'Leo sits beside Mia holding the pillow and bows his head to her with deep respect. Mia shrugs with a small proud smile, reading. The window is open.', 'pushleo'),
       ('Mia agreed. She fears nothing.', 'Mia flips her hair with a proud smile, holding her book. Leo nods admiringly, holding the pillow. The window is open.', 'pushmia'),
       ('Then something landed on her book.', 'A round red ladybug with black spots, the size of a coin and clearly visible, sits on the open page of Mia\'s book. Mia stares at it, frozen. Leo has not noticed. The window is open.', 'push'),
       ('A ladybug. A tiny, friendly ladybug.', 'Mia stares at the tiny red ladybug on her open book with huge eyes and her mouth open in silent horror. Leo glances over. The window is open.', 'pushmia'),
       ('Mia screamed.', 'Mia throws her book into the air and screams with her mouth wide open and her hands up. Leo leans back, startled. The window is open.', 'faces'),
       ('Mia climbed the sofa.', 'Mia stands on the sofa cushions with shaking knees, hugging a pillow, pointing down at her book on the floor. Leo sits calmly looking up at her. The window is open.', 'pull'),
       ('Leo looked at the ladybug. Then at Mia.', 'Leo sits calmly as a slow, smug smile spreads across his face. Mia stands on the sofa hugging a pillow, shaking. The window is open.', 'pushleo'),
       ('He picked up the empty glass.', 'Leo holds the empty glass with a calm, heroic face. Mia stands on the sofa hugging her pillow, terrified. The window is open.', 'still'),
       ('"Leave it to me," he said.', 'Leo winks at the camera holding the empty glass, very cool. Mia peeks out from behind her pillow, standing on the sofa. The window is open.', 'faces'),
       ('Nobody talks about the ladybug.', 'Both sit side by side on the sofa staring straight ahead with flat faces: Mia hugs a pillow, Leo holds the empty glass. The window is open.', 'pull')]),
]

# Flash-forward tease line and title, the same shape as bank.HOOKS (make.py PUNCH PACE). Two items only: these stories
# are written full length, so no extra beat is added.
HOOKS = {
    'v-keys': ('Why is Leo holding warm milk?', 'He Found His Keys. Then Checked His Pocket \U0001F511 | Leo & Mia'),
    # 2026-12-22: the tease was 'Ten minutes. One donut. Guess which.' It plays over the LAST picture, where Leo already
    # holds the plain donut, so the picture answered the question before the story began. The line now points AT it.
    'v-donut': ('Ten minutes. For this donut.', 'Why One Donut Took Him Ten Minutes \U0001F369 | Leo & Mia'),
    'v-spider': ('Who is scared now?', 'Mia Fears Nothing. Almost Nothing \U0001F577\uFE0F | Leo & Mia'),
}
MORE = {}
