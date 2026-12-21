"""OWN LANE COPY (2026-12-20, road plan Phase 1 step A, step 2): copied from doodles_engine/storybook; that folder
stays as the parked original until this copy is proven on a real build and ENGINE in ../build.py points here.
Hand-written Doodles storybook stories (2026-12-15). The free LLMs wrote stories with movement a still picture cannot show
and props that changed between shots (tests 1 to 4 were held). These are written to the same rules as "The Last Cookie":
a want, a plan, a fail, a twist; every line is something ONE still can show; every lasting change (flour, a stain, a
broken head) is repeated in every later picture. daily.py uses the next unused story here first and the LLM only when
the bank is empty. Add more stories at the end; never reorder (history is kept by id)."""

KEEP = 'Keep the same place, camera and light. '


def S(id, title, place, leo, mia, master, caption, shots):
    return {'id': id, 'title': title, 'place': place, 'leo': leo, 'mia': mia, 'master': master, 'caption': caption,
            'shots': [{'say': s, 'act': a, 'cam': c} for s, a, c in shots]}


BANK = [
    S('umbrella', 'One Umbrella, Two People ☔ | Leo & Mia', 'a rainy bus stop', 'navy raincoat', 'yellow raincoat',
      'A rainy city bus stop with a simple metal pole, puddles and falling rain, no shelter. Leo and Mia stand side by side facing the camera, waist-up. '
      'Leo\'s raincoat hood is down and his curly hair is wet. Mia holds a small CLOSED red umbrella.',
      'One umbrella. Two people. Who gets it?\nWould you share? Be honest.\n#AnimationDoodles #LeoAndMia #Shorts #RainyDay #Funny',
      [('One umbrella.', None, 'push'),
       ('Two people. Very wet hair.', 'Leo looks at Mia\'s closed red umbrella with big pleading puppy eyes, rain dripping from his wet hair. Mia holds the closed red umbrella.', 'pushleo'),
       ('Leo asked nicely.', 'Leo presses his hands together, begging, with big hopeful eyes. Mia holds the closed red umbrella against her chest with one eyebrow raised.', 'still'),
       ('Mia thought about it.', 'Mia taps her chin with one finger, eyes looking up, thinking, holding the closed red umbrella. Leo still begs with his hands pressed together.', 'pushmia'),
       ('Then she opened it.', 'Mia\'s red umbrella is now OPEN, held by Mia above her own head with a smug smile (only one umbrella, no closed umbrella anymore). Leo stands in the rain with wet hair and shocked eyes.', 'push'),
       ('Just for herself.', 'Mia holds the one open red umbrella over her own head, eyes closed, smug and dry. Leo\'s wet hair is flat on his forehead and he frowns sadly.', 'faces'),
       ('So Leo did the only thing he could.', 'Leo pulls his raincoat hood up over his head with a determined squint; Leo holds no umbrella. Mia holds the one open red umbrella over her own head and looks surprised.', 'still'),
       ('He had a hood the whole time.', 'Leo smiles smugly with his raincoat hood up and holds no umbrella. Mia holds the one open red umbrella over her own head and stares at him with her jaw dropped.', 'faces'),
       ('Nobody talked about it.', 'Both stare straight ahead with flat faces in the rain: Leo with his raincoat hood up and no umbrella, Mia holding the one open red umbrella over her own head.', 'pull')]),
    S('gift', 'The Biggest Gift Ever \U0001F381 | Leo & Mia', 'a living room with a Christmas tree', 'red flannel shirt', 'cozy cream knit sweater',
      'A cozy living room with a decorated Christmas tree and warm lights. Leo and Mia sit on the rug facing the camera. In front of Leo is a HUGE gift box '
      'wrapped in red paper with a gold bow. Mia holds a TINY wrapped gift box in her hand.',
      'The biggest box is the best gift. Right?\nWhat was the best gift you ever got?\n#AnimationDoodles #LeoAndMia #Shorts #Christmas #Gifts',
      [('Gift time.', None, 'push'),
       ('Leo got the biggest box Mia had ever seen.', 'Leo hugs the huge red gift box with both arms, eyes sparkling. Mia smiles, holding the tiny box.', 'pushleo'),
       ('Mia got... this.', 'Mia holds the tiny box up between two fingers with a flat, unimpressed face. Leo still hugs the huge red box, grinning.', 'pushmia'),
       ('Leo opened his first.', 'The huge red box is open with torn red paper around it. Leo looks inside, excited. Mia watches, holding the tiny box.', 'still'),
       ('Inside was another box.', 'Leo holds a smaller blue wrapped box with a confused face, torn red paper and the empty huge box beside him. Mia smirks, holding the tiny box.', 'pushleo'),
       ('And another.', 'Leo holds an even smaller green wrapped box with an annoyed squint, torn paper all around him. Mia grins, holding the tiny box.', 'still'),
       ('And another.', 'Leo holds a wrapped box as small as a matchbox with an exhausted face, a pile of torn paper up to his knees. Mia grins, holding the tiny box.', 'pushleo'),
       ('Inside the last one: a note.', 'Leo holds up a small folded paper note, confused, sitting in a pile of torn paper. Mia smiles smugly, holding the tiny box.', 'still'),
       ('It said, "Open Mia\'s box."', 'Mia holds her tiny box open, showing a shiny new wristwatch inside. Leo stares at it with his jaw dropped, sitting in a pile of torn paper.', 'push'),
       ('Best prank. Best gift.', 'Both laugh. Leo wears the shiny wristwatch and holds his wrist up proudly. Torn paper everywhere around them.', 'faces')]),
    S('gym', 'Leo Says He Lifts \U0001F4AA | Leo & Mia', 'an empty gym', 'grey hoodie and cap', 'sports jacket',
      'An empty bright gym with a weight rack and mirrors. Leo and Mia stand side by side facing the camera. On the floor in front of Leo lies a HUGE black '
      'barbell with big plates. Next to Mia on a bench lies one TINY pink dumbbell.',
      'Leo says he lifts. Mia says show me.\nTag the friend who skips leg day.\n#AnimationDoodles #LeoAndMia #Shorts #Gym #Funny',
      [('Leo said he lifts.', None, 'push'),
       ('Mia said, "Show me."', 'Mia crosses her arms with one eyebrow raised. Leo grins confidently and flexes one arm.', 'pushmia'),
       ('Leo chose the biggest weight in the room.', 'Leo points proudly at the huge black barbell on the floor with his chin up. Mia keeps her arms crossed.', 'still'),
       ('He gripped it with both hands.', 'Leo bends down gripping the huge barbell with both hands, face red, cheeks puffed. The barbell is still on the floor. Mia watches with arms crossed.', 'pushleo'),
       ('Nothing happened.', 'Leo still bends over the huge barbell, which has not moved from the floor. His face is very red and his eyes are squeezed shut. Mia smirks.', 'still'),
       ('Still nothing.', 'Leo still grips the barbell on the floor with sweat drops on his forehead. Mia looks at her wristwatch, bored.', 'push'),
       ('Mia picked up the tiny pink one.', 'Mia holds the tiny pink dumbbell up in one hand with a sweet smile. Leo stands next to the barbell, out of breath, red face.', 'pushmia'),
       ('Leo took it. Proudly.', 'Leo holds the tiny pink dumbbell high above his head with both arms like a champion, triumphant face. Mia gives a slow thumbs-up with a flat face.', 'faces'),
       ('Nobody tell the barbell.', 'Leo hugs the tiny pink dumbbell with a proud grin. Mia shakes her head with her eyes closed, smiling. The huge barbell is still on the floor.', 'pull')]),
    S('plant', 'Leo Had One Job \U0001FAB4 | Leo & Mia', 'a cozy living room', 'grey hoodie and cap', 'pink cardigan',
      'A cozy living room with a sofa and a window. Leo and Mia stand side by side facing the camera next to a small side table. On the table is a small '
      'droopy potted plant with a few green leaves.',
      'Mia left Leo one job. Keep the plant alive.\nAre you a plant person? Be honest.\n#AnimationDoodles #LeoAndMia #Shorts #Plants #Funny',
      [('Mia left Leo one job.', None, 'push'),
       ('Keep the plant alive.', 'Mia points at the droopy plant with a serious face. Leo salutes with a confident grin.', 'still'),
       ('Leo gave it water.', 'Leo pours water from a small watering can into the plant pot with a proud face. Mia nods.', 'pushleo'),
       ('Then more water.', 'Leo pours a big bucket of water into the plant pot. Water overflows onto the table. Mia\'s eyes go wide.', 'push'),
       ('He played it music.', 'Leo holds a small speaker next to the plant with his eyes closed and a peaceful smile. The table is wet. Mia looks confused.', 'still'),
       ('He read it a story.', 'Leo holds an open picture book toward the plant with a gentle face. The table is wet. Mia has a flat face.', 'pushleo'),
       ('The plant looked worse.', 'The plant is completely droopy, its leaves limp and brown. The table is wet. Leo stares at it with teary eyes. Mia sighs.', 'push'),
       ('Mia looked closer.', 'Mia holds one limp brown leaf between two fingers, squinting at it closely. Leo looks hopeful. The table is wet.', 'pushmia'),
       ('It was plastic.', 'Mia holds the whole plant up out of the pot, showing a plastic stem with no roots, with a deadpan face. Leo\'s jaw drops. The table is wet.', 'faces')]),
    S('bowling', 'Leo Never Misses \U0001F3B3 | Leo & Mia', 'a bowling alley lane', 'striped polo shirt', 'red hoodie',
      'A colorful bowling alley. Leo and Mia stand side by side facing the camera at the start of a lane, waist-up. Leo holds a shiny blue bowling ball, '
      'Mia holds a pink bowling ball. Far behind them at the end of the lane stand ten white pins.',
      'Leo said he never misses. The ball had other plans.\nAre you a strike or a gutter ball person?\n#AnimationDoodles #LeoAndMia #Shorts #Bowling #Funny',
      [('Leo said he never misses.', None, 'push'),
       ('He held the ball like a pro.', 'Leo holds the blue ball close to his chin with both hands, squinting with intense focus. Mia smirks, holding her pink ball.', 'pushleo'),
       ('He took a very serious breath.', 'Leo has his eyes closed and his cheeks puffed with a big breath, holding the blue ball. Mia raises an eyebrow.', 'faces'),
       ('Then his fingers got stuck.', 'Leo holds his hand up with the blue bowling ball stuck on his fingers, panicked, wide eyes. Mia\'s mouth drops open.', 'pushleo'),
       ('Mia pulled. Leo pulled.', 'Mia grips the blue ball with both hands while Leo leans back with the ball still on his fingers. Both have strained faces.', 'still'),
       ('Pop.', 'Mia holds the blue ball in her hands, surprised. Leo holds up his free red fingers, relieved.', 'push'),
       ('Mia rolled it without even looking.', 'Mia\'s hands are empty and she looks at Leo with a casual face. Far behind them all ten pins are knocked down. Leo stares at the pins.', 'still'),
       ('Strike.', 'Mia blows on her fingernails smugly. Leo stands frozen with a shocked face. Far behind them all ten pins are down.', 'faces')]),
    S('library', 'The Loudest Chips in the Library \U0001F92B | Leo & Mia', 'a quiet library table', 'brown leather jacket', 'black turtleneck',
      'A quiet library with tall bookshelves. Leo and Mia sit side by side at a wooden table facing the camera, open books in front of them. A small bag of '
      'crispy chips lies on the table in front of Leo. A closed soda can stands in front of Mia.',
      'The library was quiet. Leo was hungry.\nWhat is the loudest snack ever?\n#AnimationDoodles #LeoAndMia #Shorts #Library #Funny',
      [('The library was very quiet.', None, 'push'),
       ('Leo was very hungry.', 'Leo stares at the bag of chips with longing eyes. Mia reads her book.', 'pushleo'),
       ('He opened the chips. Slowly.', 'Leo pinches the top of the chip bag with two fingers, teeth gritted, eyes wide and careful. Mia reads.', 'pushleo'),
       ('Crinkle.', 'Mia looks up from her book at Leo with narrowed eyes. Leo freezes holding the half-open chip bag with a guilty face.', 'still'),
       ('Mia gave him the look.', 'Mia glares at Leo with one finger on her lips. Leo is frozen with the half-open chip bag, sweating.', 'pushmia'),
       ('He ate one chip in total silence.', 'Leo has one chip in his mouth, cheeks tight, eyes squeezed shut, trying not to crunch. Mia reads.', 'pushleo'),
       ('Then Mia opened her soda.', 'Mia holds her soda can open with a big fizzy spray foaming out of it, surprised. Leo stares at her with a chip in his hand.', 'push'),
       ('Leo has never been so happy.', 'Leo grins wide and points at Mia\'s foaming soda can. Mia has red cheeks, embarrassed, foam on the table.', 'faces')]),
    S('snowman', 'Leo Built a Snowman ⛄ | Leo & Mia', 'a snowy back yard', 'green puffer jacket and beanie', 'white puffer jacket and scarf',
      'A snowy back yard with a wooden fence. Leo and Mia stand side by side facing the camera, next to a small lumpy snowman with a carrot nose and two '
      'stick arms. Mia holds a perfectly round snowball in her gloves.',
      'Leo built a snowman. It was... a snowman.\nShow me your best snowman. Or your worst.\n#AnimationDoodles #LeoAndMia #Shorts #Snow #Winter',
      [('Leo built a snowman.', None, 'push'),
       ('It was... not great.', 'Leo proudly presents the lumpy snowman with both hands open and a big grin. Mia tilts her head with a doubtful face, holding her round snowball.', 'still'),
       ('Mia offered to help.', 'Mia holds up her perfect round snowball with a sweet smile. Leo looks at it suspiciously.', 'pushmia'),
       ('Leo said, "No thanks."', 'Leo holds one hand up to stop her, chin up, eyes closed, proud. Mia holds the snowball.', 'pushleo'),
       ('Then the snowman\'s head dropped off.', 'The snowman\'s head lies in the snow at its feet with the carrot nose pointing up. Leo stares at it, shocked. Mia holds the snowball.', 'push'),
       ('Leo looked at Mia.', 'Leo looks at Mia with pleading eyes and his hands pressed together. Mia smirks, holding the snowball. The snowman\'s head is on the ground.', 'still'),
       ('She put her snowball on top.', 'The snowman now has Mia\'s perfect round snowball as its head with the carrot nose. Mia dusts off her gloves proudly. Leo pouts with crossed arms.', 'push'),
       ('Best snowman ever. Leo says he built it.', 'Leo gives a proud thumbs-up beside the fixed snowman. Mia stares at him with a flat face.', 'faces')]),
    S('pancakes', 'Pancakes Without a Recipe \U0001F95E | Leo & Mia', 'a bright home kitchen', 'chef apron over a t-shirt', 'lavender dress',
      'A bright home kitchen. Leo and Mia stand side by side behind a counter facing the camera. On the counter: a mixing bowl, a bag of flour, eggs and a '
      'frying pan. Mia holds a small recipe card (no readable text).',
      'Leo made pancakes without a recipe. Mia tasted them.\nWho is the chef in your house?\n#AnimationDoodles #LeoAndMia #Shorts #Cooking #Funny',
      [('Leo was making pancakes. Without a recipe.', None, 'push'),
       ('Mia offered the recipe.', 'Mia holds the recipe card out to Leo with her eyebrows raised. Leo pushes it away with one finger, eyes closed, confident.', 'still'),
       ('Leo added flour. A lot of flour.', 'A cloud of flour covers the counter. Leo\'s face and apron are white with flour and he blinks. Mia leans away, clean, surprised.', 'push'),
       ('Then a little more.', 'Leo is covered head to toe in white flour, only his blinking eyes showing. Mia stares with her mouth open, clean.', 'pushleo'),
       ('The pancake was ready.', 'Leo, covered in white flour, proudly holds up the frying pan with a flat, burnt black pancake in it. Mia stares at it.', 'still'),
       ('Mia took one bite.', 'Mia holds a fork with a piece of black pancake at her lips, with a polite smile and watering eyes. Leo, covered in flour, watches hopefully.', 'pushmia'),
       ('"Amazing," said Mia.', 'Mia gives a thumbs-up with a forced smile and teary eyes. Leo, covered in flour, beams with joy holding the pan.', 'faces'),
       ('Tomorrow, she\'s hiding the flour.', 'Mia hugs the bag of flour behind her back with a sneaky smile. Leo, covered in flour, happily holds the pan with the burnt pancake.', 'pull')]),
    S('suitcase', 'Leo Packed Everything \U0001F9F3 | Leo & Mia', 'an airport gate', 'green puffer jacket and beanie', 'yellow raincoat',
      'An airport gate with big windows and a plane outside. Leo and Mia stand side by side facing the camera. Next to Leo stands a GIANT overstuffed '
      'suitcase, closed. Mia wears a tiny backpack.',
      'A two day trip. Leo packed for two years.\nAre you a light packer or a just in case packer?\n#AnimationDoodles #LeoAndMia #Shorts #Travel #Funny',
      [('Weekend trip. Two days.', None, 'push'),
       ('Mia packed one tiny bag.', 'Mia holds her tiny backpack up proudly with one hand. Leo stands beside his giant suitcase.', 'pushmia'),
       ('Leo packed... everything.', 'Leo hugs his giant suitcase with both arms, proud. Mia stares at it with wide eyes.', 'pushleo'),
       ('"Just in case," he said.', 'Leo holds up a yellow rubber duck with a very serious face. Mia raises her eyebrows. The giant suitcase stands beside him.', 'still'),
       ('Now it would not close.', 'The giant suitcase lies open, stuffed with clothes. Leo kneels beside it pulling the zipper with a red face. Mia has a hand on her hip.', 'push'),
       ('Leo sat on it.', 'Leo sits on top of the giant suitcase, clothes sticking out of the sides, with a strained face. Mia has a hand on her hip.', 'pushleo'),
       ('Mia sat on it too.', 'Leo and Mia both sit on top of the giant suitcase, pushing down, with strained faces.', 'still'),
       ('Zip.', 'The giant suitcase is closed. Leo and Mia sit on it and raise their hands together in triumph.', 'push'),
       ('Then Leo remembered his passport.', 'Leo sits on the closed suitcase holding his empty hands up with a horrified face. Mia slowly turns to look at him with a flat face.', 'faces')]),
    S('puzzle', 'One Piece Missing \U0001F9E9 | Leo & Mia', 'a cozy living room floor', 'blue pajamas', 'pink cardigan',
      'A cozy living room in the evening. Leo and Mia sit on the floor facing the camera behind a low table with a nearly finished jigsaw puzzle of a '
      'mountain lake. One single puzzle piece is missing in the middle.',
      '1000 pieces. 3 days. 1 piece missing.\nHave you ever lost the last piece?\n#AnimationDoodles #LeoAndMia #Shorts #Puzzle #Funny',
      [('One thousand pieces. Three days.', None, 'push'),
       ('One piece missing.', 'Both lean over the puzzle staring at the single empty hole with intense faces.', 'still'),
       ('Leo looked everywhere.', 'Leo holds up a sofa cushion, searching under it with a frantic face. Mia sits calmly. The puzzle has one hole.', 'pushleo'),
       ('Even in the cereal box.', 'Leo holds an open cereal box upside down, cereal pieces all over his pajamas, worried face. Mia sits calmly.', 'still'),
       ('Mia stayed very calm.', 'Mia sits calmly with her hands folded and a small sweet smile. Leo has cereal on his pajamas and a panicked face.', 'pushmia'),
       ('A little too calm.', 'Mia glances sideways with a sneaky smile, one hand hidden behind her back. Leo, cereal on his pajamas, looks frantic.', 'faces'),
       ('She had it the whole time.', 'Mia holds up the last puzzle piece between two fingers with a smug grin. Leo\'s jaw drops, cereal on his pajamas.', 'pushmia'),
       ('She just wanted to finish it herself.', 'The puzzle is complete. Mia raises both fists, triumphant. Leo lies back on the floor, defeated, cereal on his pajamas.', 'push')]),
    S('lights', 'Leo vs the Holiday Lights \U0001F384 | Leo & Mia', 'a snowy front porch', 'red flannel shirt', 'white puffer jacket and scarf',
      'A snowy front porch of a house at dusk. Leo and Mia stand side by side facing the camera. Leo holds a huge tangled ball of holiday string lights '
      '(not lit). Mia holds the plug end of the light cord.',
      'Every year Leo untangles the lights. Every year the lights win.\nWho untangles the lights in your house?\n#AnimationDoodles #LeoAndMia #Shorts #Christmas #Funny',
      [('Every year, Leo untangles the lights.', None, 'push'),
       ('This year, he had a plan.', 'Leo holds the tangled ball of lights up with a confident grin and one eyebrow raised. Mia is skeptical, holding the plug.', 'pushleo'),
       ('Patience.', 'Leo calmly pulls one strand of the lights with his eyes half closed, serene. Mia watches holding the plug.', 'still'),
       ('Ten minutes later.', 'The unlit string lights are wrapped around Leo\'s arms and shoulders, tangled. He looks frustrated. Mia raises an eyebrow, holding the plug.', 'push'),
       ('Twenty minutes later.', 'Leo is wrapped from neck to knees in unlit tangled string lights like a mummy, only his face showing, defeated. Mia holds the plug, smiling.', 'pushleo'),
       ('Mia plugged them in.', 'Mia pushes the plug into a socket on the porch wall with a sneaky smile. Leo, wrapped in the unlit lights, has wide eyes.', 'still'),
       ('They worked.', 'Leo, wrapped from neck to knees in the string lights, now glowing in bright colors in the dusk, looks surprised. Mia laughs with her eyes closed.', 'push'),
       ('Best decoration on the street.', 'Leo, glowing in the colorful lights, poses with a proud grin and a thumbs-up. Mia holds up her phone to take a picture, back of the phone to the camera.', 'faces')]),
    S('hotsauce', 'One Drop, She Said \U0001F336️ | Leo & Mia', 'a pizza restaurant booth', 'hawaiian shirt', 'denim overalls',
      'A cozy pizza restaurant. Leo and Mia sit side by side in a booth facing the camera. A pizza is on the table, and a tiny red bottle of hot sauce with a '
      'plain label (no text). A glass of milk stands in front of Mia.',
      'Leo loves spicy food. Allegedly.\nHow spicy can you go? Be honest.\n#AnimationDoodles #LeoAndMia #Shorts #Spicy #Funny',
      [('Leo loves spicy food. He says.', None, 'push'),
       ('Mia slid him the hot sauce.', 'Mia pushes the tiny red hot sauce bottle toward Leo with one finger and a sneaky smile. Leo looks at it confidently.', 'pushmia'),
       ('"One drop," she warned.', 'Mia holds up one finger with a serious face. Leo waves his hand, eyes closed, smug.', 'still'),
       ('Leo used the whole bottle.', 'Leo holds the empty hot sauce bottle upside down over his pizza slice, now covered in red sauce, with a proud grin. Mia\'s eyes go wide.', 'push'),
       ('First bite. Fine.', 'Leo chews a bite of the red pizza with a cool, calm face. Mia leans in, staring at him.', 'pushleo'),
       ('Second bite. Less fine.', 'Leo\'s face is bright red, eyes watering, sweat drops, lips pressed tight. Mia leans in.', 'pushleo'),
       ('Third bite. Steam.', 'Leo\'s face is tomato red with cartoon steam coming out of his ears and tears on his cheeks. Mia holds out her glass of milk.', 'still'),
       ('Leo loves mild food now.', 'Leo holds the empty milk glass with a white milk mustache and a sheepish smile. Mia grins.', 'faces')]),
    S('selfie', 'The Perfect Sunset Selfie \U0001F305 | Leo & Mia', 'a rooftop at sunset', 'brown leather jacket', 'black turtleneck',
      'A city rooftop at golden sunset with the skyline behind. Leo and Mia stand side by side facing the camera, waist-up. Mia holds a phone up at arm\'s '
      'length, back of the phone to the camera.',
      'Perfect sunset. Perfect selfie. Almost.\nWho always ruins the photo in your group?\n#AnimationDoodles #LeoAndMia #Shorts #Sunset #Funny',
      [('Perfect sunset. Perfect selfie.', None, 'push'),
       ('Leo blinked.', 'Mia holds the phone up smiling. Leo has his eyes shut in a goofy blink.', 'pushleo'),
       ('Leo sneezed.', 'Mia holds the phone up, her smile tight. Leo sneezes with his eyes squeezed and nose scrunched.', 'pushleo'),
       ('Leo had hair in his eyes.', 'Leo\'s curly hair is blown over his eyes by the wind. Mia holds the phone up with narrowed eyes.', 'still'),
       ('Finally, Leo was perfect.', 'Leo smiles perfectly at the phone with his eyes open. Mia holds the phone up, relieved.', 'push'),
       ('But the sun was gone.', 'The sky behind them is now dark blue night with city lights. Leo still smiles perfectly. Mia holds the phone with a deflated face.', 'still'),
       ('"Nice night photo," said Leo.', 'In the night, Leo gives a big thumbs-up and a grin. Mia stares at him, unamused, holding the phone.', 'faces'),
       ('Mia cropped him out.', 'In the night, Mia smiles at her phone screen alone, the phone\'s back to the camera. Leo pouts with crossed arms.', 'pull')]),
    S('movie', 'Leo Does Not Get Scared \U0001F37F | Leo & Mia', 'a dark movie theater row', 'orange sweater', 'striped sweater',
      'A dark movie theater. Leo and Mia sit side by side in red seats facing the camera, faces lit by the glow of the screen. Leo holds a big bucket of '
      'popcorn on his lap.',
      'Leo does not get scared. He said so himself.\nWho screams first at scary movies?\n#AnimationDoodles #LeoAndMia #Shorts #Movies #Funny',
      [('Scary movie night.', None, 'push'),
       ('Leo said he does not get scared.', 'Leo leans back relaxed with a smug grin, one hand in the popcorn bucket. Mia looks at him doubtfully.', 'pushleo'),
       ('Then the music got quiet.', 'Both stare straight ahead with tense wide eyes. Leo is frozen holding one piece of popcorn.', 'still'),
       ('Very quiet.', 'Leo sweats with huge eyes, clutching the popcorn bucket to his chest. Mia calmly eats one piece of popcorn.', 'faces'),
       ('Leo screamed. The popcorn did not survive.', 'The empty popcorn bucket is upside down on Leo\'s head, popcorn all over his sweater and lap, embarrassed face. Mia eats calmly.', 'push'),
       ('It was a toothpaste commercial.', 'Leo sits with the bucket on his head and a flat red-faced stare, popcorn all over him. Mia laughs hard with her eyes closed.', 'faces'),
       ('Mia saved it. Forever.', 'Mia holds up her phone recording Leo, back of the phone to the camera, laughing. Leo sits with the bucket on his head, popcorn everywhere, defeated.', 'pushmia')]),
]


# 2026-12-16 punch pace (make.py): each story opens with a FLASH-FORWARD, the payoff picture plus this short tease line,
# and gets a title that teases the joke. The third item is one more beat of real content, spoken over the picture of the
# line before the punchline (it only restates what that picture shows), so the Short reaches about 20 s without slowing down. Keyed by id; stories without an entry use their own title and a generic tease.
HOOKS = {
    'umbrella': ('Who got the umbrella?', 'She Had the Only Umbrella ☔ | Leo & Mia', 'Mia looked at her umbrella. Then at his hood.'),
    'gift': ('Why is Leo buried in paper?', 'The Box Inside the Box Inside the Box 🎁 | Leo & Mia', 'Leo read it twice.'),
    'gym': ('How did Leo end up with the pink one?', 'He Said He Lifts. Then This 💪 | Leo & Mia', 'He held it like a trophy.'),
    'plant': ('A whole week of care. Look closer.', 'He Kept This Plant Alive... Sort Of 🪴 | Leo & Mia', 'Very, very close.'),
    'bowling': ('Leo never misses. Watch his fingers.', 'He Never Misses... Until His Fingers 🎳 | Leo & Mia', 'Not even a glance.'),
    'library': ('Quiet library. Very loud snack.', 'The Loudest Snack in a Quiet Library 🤫 | Leo & Mia', 'Pssssst. Very loud.'),
    'snowman': ('He built it himself. Mostly.', 'Leo Built This Snowman. Mostly ⛄ | Leo & Mia', 'A perfect fit.'),
    'pancakes': ('Why is everything white?', 'No Recipe Needed, He Said 🥞 | Leo & Mia', 'She was still chewing.'),
    'suitcase': ('Two people. One suitcase. Why?', 'He Packed Everything Except One Thing 🧳 | Leo & Mia', 'Closed. Finally.'),
    'puzzle': ('Three days. One missing piece. Guess who.', 'Who Hid the Last Puzzle Piece? 🧩 | Leo & Mia', 'All three days.'),
    'lights': ('Twenty minutes of knots. Then this.', 'He Untangled for 20 Minutes. She Took 2 Seconds 🎄 | Leo & Mia', 'Every single bulb.'),
    'hotsauce': ('Why is Leo steaming?', 'One Drop, She Said. He Used the Bottle 🌶️ | Leo & Mia', 'Real steam.'),
    'selfie': ('Where did Leo go?', 'The Sunset Selfie Went Wrong 🌅 | Leo & Mia', 'Mia did not answer.'),
    'movie': ('What made Leo scream?', 'He Never Gets Scared. Then This Ad 🍿 | Leo & Mia', 'Leo said it was the music.'),
}


# 2026-12-16 owner: "they are very short" (16 to 20 s). MORE adds real story beats (two escalating attempts or
# misunderstandings and a quick button), not slower reading, so each Short runs about 25 to 35 s. Each entry:
# (insert AFTER this original shot index, say, act, cam). Inserted acts never add a lasting change that later
# original shots would contradict. When a story has MORE, its HOOKS "extra" line is not used.
MORE = {
    'gym': [
        (2, 'First, a warm-up.', 'Leo stretches both arms high above his head with a cocky grin. Mia keeps her arms crossed. The huge barbell is on the floor.', 'pushleo'),
        (2, 'A very long warm-up.', 'Leo bends down touching his toes with a strained face and his tongue out. Mia looks at her wristwatch, bored. The huge barbell is on the floor.', 'still'),
        (5, 'Plan B: a pep talk.', 'Leo kneels next to the huge barbell and whispers to it with a serious face, one hand on the bar. Mia stares with a flat face. The barbell is on the floor.', 'pushleo'),
        (5, 'The barbell did not care.', 'Leo grips the huge barbell again with both hands, face purple, eyes bulging; the barbell has not moved from the floor. Mia covers her smile with one hand.', 'push'),
        (6, 'Leo said, "That one is for babies."', 'Leo waves one hand dismissively with his nose in the air, out of breath. Mia holds the tiny pink dumbbell out toward him with a sweet smile.', 'faces'),
        (7, 'Ten reps. Full speed.', 'Leo curls the tiny pink dumbbell up to his face with a fierce, sweaty face. Mia counts on her fingers with a deadpan face.', 'faces'),
        (7, 'Mia counted to two.', 'Mia holds up two fingers with raised eyebrows. Leo sits on the bench, exhausted and sweating, holding the tiny pink dumbbell.', 'still')],
    'plant': [
        (1, 'Leo had a plan. A big one.', 'Leo holds up a long blank paper list toward the camera with a proud grin (no writing on it). Mia raises one eyebrow. The droopy plant is on the table.', 'pushleo'),
        (3, 'The plant was swimming.', 'The plant pot overflows with water and a puddle spreads on the wet table. Leo gives a proud thumbs-up. Mia holds her head with both hands.', 'still'),
        (5, 'He tucked it in with a blanket.', 'Leo wraps a tiny knitted blanket around the plant pot with a gentle smile. The table is wet. Mia stares, speechless.', 'pushleo'),
        (5, 'He sang it a lullaby.', 'Leo sings with his eyes closed and one hand on his chest, leaning close to the plant. The table is wet. Mia covers her ears with both hands.', 'faces'),
        (6, 'A whole week of love. Nothing.', 'Leo kneels by the table holding the pot with the limp brown plant, crying big cartoon tears. The table is wet. Mia pats his head.', 'pushleo'),
        (8, 'Leo watered a plastic plant for a week.', 'Leo holds the plastic plant up close to his face with a shocked, hurt look. Mia pats his shoulder with a deadpan face. The table is wet.', 'faces'),
        (8, 'He still says it looked happier.', 'Leo hugs the plastic plant to his chest with a proud smile. Mia covers her face with one hand. The table is wet.', 'pull')],
    'bowling': [
        (2, 'He checked the wind.', 'Leo holds up one finger in the air with a serious squint, the blue ball under his other arm. Mia stares with a flat face, holding her pink ball.', 'pushleo'),
        (2, 'Indoors.', 'Mia gestures at the ceiling with one open hand and a deadpan face, holding her pink ball. Leo still holds up his finger, serious, the blue ball under his arm.', 'faces'),
        (4, 'Mia had an idea.', 'Mia holds up a small bottle of hand lotion with a clever smile. Leo holds up his hand with the blue ball stuck on his fingers, hopeful.', 'pushmia'),
        (4, 'A lot of lotion.', 'Leo\'s hand and the blue ball stuck on his fingers drip with white lotion. Leo makes a disgusted face. Mia squeezes the lotion bottle.', 'still'),
        (7, 'Leo said it was his ball.', 'Leo points at himself proudly with his thumb, chin up. Mia stares with her arms crossed. Far behind them all ten pins are down.', 'pushleo'),
        (7, 'So Mia gave it back.', 'Mia hands the blue ball to Leo with a sweet smile. Leo takes it confidently. Far behind them the ten pins stand again.', 'still'),
        (7, 'His fingers got stuck again.', 'Leo holds up his hand with the blue ball stuck on his fingers again, panicked, wide eyes. Mia laughs with her eyes closed, holding her pink ball.', 'faces')],
    'library': [
        (1, 'He had a plan: be a ninja.', 'Leo looks left and right with narrowed sneaky eyes, both hands hovering over the bag of chips. Mia reads her book.', 'pushleo'),
        (3, 'He tried the other corner.', 'Leo turns the half-open chip bag sideways and pinches another corner with a careful face. Mia glares at him over her book.', 'still'),
        (3, 'Crinkle. Crinkle.', 'Leo freezes holding the chip bag, sweat on his forehead, a guilty grin. Mia lowers her book and glares harder.', 'faces'),
        (5, 'He let it melt. It took a while.', 'Leo sits very still with a chip in his mouth, cheeks puffed, eyes crossed, both hands flat on the table. Mia turns a page.', 'pushleo'),
        (5, 'Mia was proud of him.', 'Mia gives Leo a small approving nod with a soft smile. Leo gives a tiny thumbs-up, cheeks full.', 'faces'),
        (7, 'So Leo opened the chips. All the way.', 'Leo tears the chip bag wide open with a huge happy grin, chips spilling onto the table. Mia has red cheeks, soda foam on the table.', 'push'),
        (7, 'Fair is fair.', 'Leo crunches a big handful of chips with a huge grin. Mia hides her red face behind her book. Soda foam and chips on the table.', 'faces')],
    'snowman': [
        (1, 'Leo called it modern art.', 'Leo frames the lumpy snowman with his fingers like a picture frame, squinting like an artist. Mia holds her round snowball, unimpressed.', 'pushleo'),
        (3, 'Leo gave it a pep talk.', 'Leo stands in front of the lumpy snowman with both fists clenched, giving a passionate speech. Mia holds her round snowball with her eyebrows raised.', 'still'),
        (4, 'He put it back on.', 'Leo holds the snowman\'s head in both hands, lifting it back onto the body, tongue out in focus. Mia holds her round snowball.', 'pushleo'),
        (4, 'Off again.', 'The snowman\'s head lies in the snow at its feet again, the carrot nose pointing up. Leo throws his empty hands up in frustration. Mia bites her lip, holding her snowball.', 'still'),
        (4, 'And again.', 'Leo lies face down in the snow next to the snowman\'s head on the ground, defeated. Mia holds her round snowball, trying not to laugh.', 'push'),
        (7, 'Then Mia made a tiny one next to it.', 'A tiny perfect snowman with a little carrot nose stands next to the fixed snowman. Mia points at it with a sweet smile. Leo frowns.', 'still'),
        (7, 'It looked just like Leo.', 'Leo crouches next to the tiny snowman, comparing faces with a squint. Mia laughs with her eyes closed. The fixed snowman stands behind them.', 'faces')],
    'pancakes': [
        (1, '"I am a natural," said Leo.', 'Leo cracks an egg over the mixing bowl with one hand and a cocky grin; bits of eggshell drop into the bowl. Mia winces.', 'pushleo'),
        (1, 'Extra crunch.', 'Leo picks a piece of eggshell out of the bowl with a shrug. Mia stares at him with a flat face.', 'still'),
        (3, 'He flipped the pancake. Hard.', 'Leo, covered in white flour, holds the frying pan up high with both hands, eyes looking at the ceiling. Mia ducks, clean.', 'push'),
        (3, 'It did not come down.', 'Leo, covered in white flour, looks up at the ceiling holding an empty frying pan, confused. Mia looks up too, mouth open.', 'faces'),
        (3, 'Pancake number two.', 'Leo, covered in white flour, pours batter into the frying pan with a determined face. Mia shakes her head slowly.', 'still'),
        (7, 'Then the first pancake came down.', 'A flat pancake now sits on top of Leo\'s head; Leo is covered in white flour and freezes with wide eyes. Mia gasps, hugging the bag of flour.', 'faces'),
        (7, 'Breakfast was served.', 'Leo, covered in white flour with a pancake on his head, gives a thumbs-up. Mia laughs so hard she cries, hugging the bag of flour.', 'pull')],
    'suitcase': [
        (3, 'Three umbrellas. Just in case.', 'Leo holds up three closed umbrellas at once with a serious face. Mia covers her eyes with one hand. The giant suitcase stands beside him.', 'pushleo'),
        (3, 'A toaster. Just in case.', 'Leo holds up a shiny toaster with a proud grin. Mia stares at him with a flat face. The giant suitcase stands beside him.', 'still'),
        (6, 'They bounced. It bounced back.', 'Leo and Mia both sit on the giant suitcase with puffed cheeks, clothes sticking out of the sides, the lid bulging up under them.', 'push'),
        (6, 'Something inside squeaked.', 'Leo and Mia sit on the giant suitcase and freeze, looking down at it, surprised. A yellow rubber duck peeks out of the zipper.', 'faces'),
        (8, 'It was in the suitcase.', 'Leo points slowly down at the closed giant suitcase under him with a horrified face. Mia puts her face in her hands.', 'faces'),
        (8, 'At the very bottom.', 'The giant suitcase lies open with clothes everywhere and Leo digs inside up to his shoulders. Mia stands with a hand on her hip.', 'still'),
        (8, 'Under the toaster.', 'Leo holds up a plain passport (no text) and the shiny toaster with a sheepish grin, clothes everywhere. Mia stares at him with a flat face.', 'faces')],
    'puzzle': [
        (3, 'He checked his socks.', 'Leo holds one foot up and peers into his sock with a frantic face, cereal on his pajamas. Mia sits calmly.', 'pushleo'),
        (3, 'He even asked the puzzle.', 'Leo leans over the puzzle and whispers to the empty hole with pleading eyes, cereal on his pajamas. Mia sits calmly.', 'faces'),
        (3, 'The puzzle did not answer.', 'Leo lies flat on his back on the floor, staring at the ceiling, cereal on his pajamas. Mia sits calmly with a small smile.', 'still'),
        (5, 'Leo noticed her hand.', 'Leo squints suspiciously at Mia\'s hidden hand, cereal on his pajamas. Mia smiles innocently with one hand behind her back.', 'pushleo'),
        (5, '"Show me your hand," said Leo.', 'Leo points at Mia. Mia shows her other hand, empty, with an innocent smile. Leo has cereal on his pajamas.', 'faces'),
        (5, '"The other hand."', 'Leo crosses his arms with a stern face, cereal on his pajamas. Mia\'s innocent smile freezes.', 'still'),
        (7, 'Then she broke it up. To do it again.', 'Mia sweeps the finished puzzle into a box with a happy grin. Leo lies on the floor with his mouth open in a silent scream, cereal on his pajamas.', 'push')],
    'lights': [
        (2, 'Five minutes later.', 'Leo pulls a strand with gritted teeth; the unlit tangled lights are wrapped around one wrist. Mia holds the plug.', 'still'),
        (2, 'He tried pulling harder.', 'Leo leans back pulling the tangled unlit lights with both hands, face red. Mia holds the plug, eyebrows raised.', 'push'),
        (4, 'He could not feel his arms.', 'Leo, wrapped from neck to knees in unlit tangled lights, wiggles with a panicked face. Mia covers her mouth to hide a laugh, holding the plug.', 'faces'),
        (4, 'Mia had an idea.', 'Mia holds up the plug with a sneaky grin and one raised eyebrow. Leo, wrapped in the unlit lights, shakes his head no with wide eyes.', 'pushmia'),
        (6, 'Leo looked amazing.', 'Leo, wrapped in the glowing colorful lights in the dusk, looks down at himself in wonder. Mia gives two thumbs-up.', 'pushleo'),
        (7, 'Then Mia added a bow.', 'Leo, glowing in the colorful lights, now has a big red bow on top of his head and a flat face. Mia claps happily.', 'still'),
        (7, 'He stayed up until New Year.', 'Leo, glowing in the colorful lights with the big red bow on his head, stands stiff by the door like a statue, deadpan. Mia sips from a mug of hot cocoa next to him, smiling.', 'pull')],
    'hotsauce': [
        (2, 'Leo laughed at her.', 'Leo laughs with his head back and one hand on his belly. Mia holds up one finger, unamused.', 'pushleo'),
        (3, 'Then he added a little more.', 'Leo shakes a second red hot sauce bottle over his red pizza slice with a confident grin; the empty bottle lies on the table. Mia\'s eyes are wide.', 'still'),
        (5, 'He said it was fine.', 'Leo gives a shaky thumbs-up with a bright red face and watering eyes. Mia leans in, staring at him.', 'faces'),
        (5, 'His ears did not agree.', 'Leo\'s ears glow bright red and his face is red and sweating. Mia points at his ears with a grin.', 'pushleo'),
        (6, 'He took the milk.', 'Leo gulps the glass of milk with his eyes squeezed shut, steam coming from his ears, red face. Mia watches with a grin.', 'push'),
        (7, 'Then Mia tried one drop.', 'Mia puts one tiny drop of red sauce on her pizza slice and takes a calm bite. Leo, with a milk mustache, watches wide-eyed.', 'pushmia'),
        (7, 'She asked for more.', 'Mia holds up her empty plate with a calm smile, not sweating at all. Leo, with a milk mustache, stares with his jaw dropped.', 'faces')],
    'selfie': [
        (3, 'Then Leo made a face.', 'Leo crosses his eyes and sticks out his tongue at the phone. Mia holds the phone up, her smile gone.', 'pushleo'),
        (3, 'On purpose.', 'Leo grins mischievously. Mia lowers the phone slightly and glares at him.', 'faces'),
        (3, 'Mia counted to three.', 'Mia holds the phone up with a strict face and three fingers raised on her free hand. Leo stands straight like a soldier.', 'still'),
        (5, 'Leo said, "Tomorrow, then."', 'In the night, Leo points at the dark sky with a hopeful smile. Mia holds the phone with a flat face.', 'pushleo'),
        (7, 'Leo tried his own selfie.', 'In the night, Leo holds his own phone up at arm\'s length with a big grin, back of the phone to the camera. Mia smiles at her own phone, ignoring him.', 'pushleo'),
        (7, 'The flash was on.', 'In the night, a bright white flash from Leo\'s phone lights his face; his eyes are squeezed shut. Mia looks over, startled.', 'push'),
        (7, 'Best photo of the year.', 'In the night, Leo shows his phone to Mia proudly (screen facing her, not the camera), still squinting. Mia laughs with her eyes closed.', 'faces')],
    'movie': [
        (1, 'He put his feet up.', 'Leo leans back with his feet up and one hand behind his head, smug, the popcorn bucket on his lap. Mia takes popcorn from his bucket.', 'pushleo'),
        (3, 'A door creaked on screen.', 'Leo\'s eyes are huge and his hair stands up, clutching the popcorn bucket. Mia calmly eats one piece of popcorn.', 'faces'),
        (3, 'Leo hid behind the popcorn.', 'Leo holds the popcorn bucket in front of his face, only his wide eyes peeking over the top. Mia calmly eats popcorn.', 'pushleo'),
        (5, 'He said he was stretching.', 'Leo, with the popcorn bucket on his head and popcorn all over him, stretches his arms with a fake casual smile. Mia laughs.', 'faces'),
        (5, 'Mia got him a new bucket.', 'Mia holds out a full new popcorn bucket to Leo with a sweet smile. Leo, the empty bucket still on his head and popcorn all over him, takes it carefully.', 'still'),
        (6, 'Then the real movie started.', 'In the dark, Leo grips the new popcorn bucket with huge eyes, popcorn all over him. Mia leans forward, excited.', 'push'),
        (6, 'Leo watched it through his fingers.', 'Leo peeks through his fingers with huge eyes, popcorn all over him. Mia smiles at the screen.', 'faces'),
        (6, 'The whole movie.', 'Leo still peeks through his fingers, sunk low in his seat, popcorn everywhere. Mia smiles sleepily.', 'pull')],
}

# 2026-12-16: two more beats each, so the bank stories land at about 25 to 30 s.
for _k, _v in {
    'gym': [(0, 'He said it in front of the mirror. Twice.', 'Leo flexes both arms at the mirror with a cocky grin. Mia rolls her eyes with her arms crossed. The huge barbell is on the floor.', 'pushleo'), (8, 'The barbell is still there. Waiting.', 'The huge black barbell lies on the floor in the front. Leo, in the back, hugs the tiny pink dumbbell and looks away nervously. Mia smirks.', 'pull')],
    'plant': [(2, 'Every hour. On the hour.', 'Leo pours water from the small watering can into the pot again, looking at his wristwatch. Mia frowns.', 'still'), (4, 'Mostly opera.', 'Leo holds the small speaker up to the plant and sings dramatically with one arm stretched out. The table is wet. Mia stares with her mouth open.', 'faces')],
    'bowling': [(0, 'Not once. Not ever. Never.', 'Leo taps his chest with his fist and a very serious face, holding the blue ball under his arm. Mia smirks, holding her pink ball.', 'pushleo'), (5, 'His fingers were bright red. And very free.', 'Leo wiggles his red, lotion-shiny fingers in front of his face with relief. Mia holds the blue ball, laughing.', 'faces')],
    'library': [(0, 'So quiet you could hear a page turn.', 'Mia slowly turns a page of her book with a calm face. Leo sits very still, staring at the bag of chips.', 'push'), (4, 'Leo nodded. Very slowly.', 'Leo nods very slowly with wide careful eyes, frozen holding the half-open chip bag. Mia keeps one finger on her lips.', 'faces')],
    'snowman': [(2, 'It was very round. Suspiciously round.', 'Mia holds up her perfect round snowball next to her face with a sweet smile. Leo narrows his eyes at it suspiciously.', 'faces'), (5, '"Fine," said Leo. "Just this once."', "Leo turns his face away with his arms crossed and holds one hand out toward Mia. Mia smiles, holding the snowball. The snowman's head is on the ground.", 'pushleo')],
    'pancakes': [(2, 'The kitchen went white.', "A big white cloud of flour fills the kitchen; only Leo's blinking eyes show inside it. Mia waves the flour away from her clean face.", 'push'), (5, 'It was crunchy. On the inside.', 'Mia chews slowly with a polite smile and watering eyes. Leo, covered in flour, leans in with a hopeful face.', 'faces')],
    'suitcase': [(1, 'A toothbrush. A sweater. Done.', 'Mia shows a toothbrush and a folded sweater with a calm smile, her tiny backpack open. Leo stares at it, confused. The giant suitcase stands beside him.', 'pushmia'), (4, 'He pulled. The zipper pulled back.', 'Leo leans back pulling the zipper with both hands, face red, the giant suitcase still open and stuffed. Mia shakes her head.', 'push')],
    'puzzle': [(1, 'They checked the box. Empty.', 'Leo holds the empty puzzle box upside down with a worried face. Mia sits calmly with her hands folded.', 'still'), (6, 'Leo did not blink for a full minute.', 'Leo stares at Mia with wide unblinking eyes, cereal on his pajamas. Mia holds the last puzzle piece and smiles sweetly.', 'faces')],
    'lights': [(1, 'Step one: find the end.', 'Leo holds the tangled ball of lights close to his face, squinting at it like a detective. Mia holds the plug.', 'pushleo'), (5, 'Leo said, "Wait."', 'Leo, wrapped from neck to knees in unlit lights, opens his eyes wide with a pleading face. Mia holds the plug next to the socket with a sneaky smile.', 'faces')],
    'hotsauce': [(1, 'The hottest one in the house.', 'Mia holds the tiny red hot sauce bottle up next to her face with a wicked grin. Leo looks at it with a confident smile.', 'pushmia'), (4, 'Leo smiled. Very calmly. Too calmly.', 'Leo smiles calmly with a single drop of sweat on his forehead, chewing. Mia leans in, squinting at him.', 'faces')],
    'selfie': [(1, 'Take two.', 'Mia holds the phone up again with a determined smile. Leo stands ready with a stiff grin.', 'still'), (6, 'Mia said nothing. For a long time.', 'In the night, Mia stares at Leo with a flat face, holding the phone. Leo keeps his thumbs-up, slowly losing his grin.', 'faces')],
    'movie': [(2, 'Leo stopped chewing.', 'Leo freezes with one piece of popcorn halfway to his open mouth, wide eyes. Mia watches the screen calmly.', 'pushleo'), (4, 'Popcorn. Everywhere. Even in his ears.', 'Leo sits with the empty bucket on his head, popcorn on his sweater, lap and in his hair, frozen. Mia picks one piece of popcorn off his shoulder and eats it.', 'faces')],
}.items():
    MORE[_k] = MORE[_k] + _v


def expand(b):
    """The story's shots with the MORE beats inserted (2026-12-16, ~25 to 35 s)."""
    shots = [dict(x) for x in b['shots']]
    out, extra = [], {}
    for after, say, act, cam in MORE.get(b['id'], []):
        extra.setdefault(after, []).append({'say': say, 'act': act, 'cam': cam})
    for i, x in enumerate(shots):
        out.append(x)
        out.extend(extra.get(i, []))
    return out
MORE['lights'] = MORE['lights'] + [(3, 'He talked to the knots. Nicely, at first.', 'Leo frowns at a big knot of unlit lights on his arm and scolds it with one finger raised. Mia holds the plug, smiling.', 'pushleo')]
MORE['selfie'] = MORE['selfie'] + [(4, 'Mia held her breath. Leo held his smile.', 'Mia holds the phone up very still with her cheeks puffed, holding her breath. Leo smiles perfectly, frozen.', 'faces')]


# 2026-12-19 LENGTH: owner asked on 2026-12-18 for 40 to 60 s Shorts. That change was made in the DIALOGUE engine, which
# is parked, and missed this file, which is what actually posts. Measured (ffprobe on final.mp4): snowman 33.6 s
# (Dec 19), library 34.4 s (Dec 18); about 0.39 s per word counted here. So a story needs 105 to 150 words.
# More beats of real story, never slower reading (owner 2026-12-16). Never add a beat after the LAST shot: its
# picture is the opening hook. Metric: video length in seconds, not views.
MORE['suitcase'] = MORE['suitcase'] + [
    (3, 'A snorkel. For a city trip.', 'Leo wears a snorkel and diving mask on his face and stands very seriously. Mia blinks at him. The giant suitcase stands beside him.', 'pushleo'),
    (3, 'A frying pan. Just in case.', 'Leo holds a frying pan up high like a trophy with a proud grin. Mia pinches the bridge of her nose. The giant suitcase stands beside him.', 'still'),
    (3, '"In case of what?" Mia asked.', 'Mia spreads both hands, asking. Leo thinks hard with one finger on his chin. The giant suitcase stands beside him.', 'pushmia'),
    (3, 'Leo thought. Then packed a second duck.', 'Leo holds up two yellow rubber ducks, one in each hand, proud. Mia stares at him with a flat face. The giant suitcase stands beside him.', 'faces'),
    (4, 'He tried asking nicely.', 'Leo kneels with his hands pressed together, pleading with the open stuffed giant suitcase. Mia looks at her wristwatch.', 'pushleo'),
    (5, 'It lifted him up instead.', 'Leo sits on the bulging lid of the giant suitcase, raised high with his legs dangling and a worried face. Mia looks up at him.', 'push'),
    (7, 'They did not dare move.', 'The giant suitcase is closed. Leo and Mia sit on it frozen, wide eyes, hands gripping its edges.', 'faces'),
    (7, 'Boarding in two minutes.', 'Leo and Mia sit on the closed giant suitcase. Mia points toward the big window and the plane outside. Leo gives a relaxed thumbs up.', 'pushmia'),
]
MORE['puzzle'] = MORE['puzzle'] + [
    (0, 'Leo placed nine hundred. He counted.', 'Leo points proudly at the nearly finished puzzle with a smug grin. Mia nods calmly. The puzzle has one hole.', 'pushleo'),
    (2, 'Under the rug. Nothing.', 'Leo lifts a corner of the rug and peers under it with a frantic face. Mia sits calmly. The puzzle has one hole.', 'push'),
    (2, 'Behind the plant. A sock.', 'Leo holds up one lost sock next to a potted plant with a confused face. Mia sits calmly. The puzzle has one hole.', 'still'),
    (3, 'Mia offered him tea.', 'Mia holds a cup of tea out toward Leo with a sweet smile. Leo lies flat on his back on the floor, cereal on his pajamas.', 'pushmia'),
    (4, 'She even hummed a little.', 'Mia hums with her eyes closed and a small smile, hands folded. Leo, cereal on his pajamas, stares at her, puzzled.', 'pushmia'),
    (5, 'Mia looked at the ceiling.', 'Mia looks up at the ceiling, whistling, one hand still hidden behind her back. Leo leans closer with a stern face, cereal on his pajamas.', 'faces'),
    (6, '"Since day one," said Mia.', 'Mia shrugs happily, holding the last puzzle piece. Leo holds his head with both hands, cereal on his pajamas.', 'faces'),
]
# 2026-12-19, same reason: the last four stories, each about 30 s before (77 to 82 words). Only Leo and Mia appear.
MORE['lights'] = MORE['lights'] + [
    (0, 'Last year took three hours.', 'Leo stares at the tangled ball of unlit lights in his hands with a tired face. Mia holds the plug and nods.', 'pushleo'),
    (1, 'There was no end.', 'Leo turns the tangled ball of unlit lights around and around, searching it with a confused face. Mia holds the plug.', 'push'),
    (2, 'The knot got a friend.', 'Leo stares in shock at two big knots in the unlit lights, the lights wrapped around one wrist. Mia holds the plug.', 'pushleo'),
    (3, 'Then not so nicely.', 'Leo shouts at a big knot on his arm with his mouth wide open, unlit lights wrapped around his arms and shoulders. Mia holds the plug and covers one ear.', 'faces'),
    (3, 'Mia offered to help. Leo said no.', 'Mia reaches one hand toward the lights. Leo, his arms and shoulders wrapped in unlit lights, turns away with his chin up.', 'pushmia'),
    (4, 'A bad idea, Leo was sure.', 'Leo, wrapped from neck to knees in unlit tangled lights, narrows his eyes at Mia. Mia holds the plug with an innocent smile.', 'faces'),
    (6, 'Even the snow looked impressed.', 'Leo, wrapped in the glowing colorful lights in the dusk, with snowflakes sparkling in the colors around him. Mia looks up, smiling.', 'pull'),
    (6, 'Mia took forty photos.', 'Mia holds her phone up taking pictures, back of the phone to the camera, grinning. Leo, wrapped in the glowing colorful lights, poses with his chin up.', 'pushmia'),
]
MORE['hotsauce'] = MORE['hotsauce'] + [
    (0, 'He says it a lot.', 'Leo points at himself with a proud grin, chest out. Mia rolls her eyes. The pizza and the tiny red bottle are on the table.', 'pushleo'),
    (1, 'The bottle was very small. Suspiciously small.', 'Leo holds the tiny red bottle between two fingers and squints at it, unimpressed. Mia grins.', 'pushleo'),
    (2, '"Drops are for beginners," he said.', 'Leo twists the cap off the tiny red bottle with a smug face. Mia leans back with her arms crossed.', 'still'),
    (4, '"See? Nothing," said Leo.', 'Leo spreads his hands with a calm smile and one drop of sweat on his forehead, the red pizza slice in front of him. Mia leans in, squinting.', 'faces'),
    (5, 'His eyes filed a complaint.', 'Tears stream down Leo\'s bright red sweating face, his lips pressed tight. Mia holds out a napkin.', 'pushleo'),
    (5, 'He fanned his tongue.', 'Leo sticks his tongue out and fans it with both hands, bright red sweating face. Mia grins.', 'faces'),
    (6, 'All of it. In one breath.', 'Leo holds the glass upside down over his open mouth for the last drop of milk, red face, steam coming from his ears. Mia watches with a grin.', 'pushleo'),
]
MORE['selfie'] = MORE['selfie'] + [
    (0, 'Mia had waited all week.', 'Mia points happily at the golden sunset behind them, the phone in her other hand. Leo nods.', 'pushmia'),
    (2, 'Take three. Leo yawned.', 'Mia holds the phone up with a strained smile. Leo yawns with his mouth wide open.', 'faces'),
    (2, 'Take four. Leo checked his teeth.', 'Leo bares his teeth wide at the phone like a mirror. Mia holds the phone up, one eye twitching.', 'pushleo'),
    (3, 'Leo moved on two.', 'Leo leans far out to one side with a silly grin. Mia holds the phone up with three fingers raised, glaring at him.', 'faces'),
    (3, 'The sun started to hurry.', 'The sun sits low and orange-red on the skyline behind them. Mia glances back at it with a worried face, phone up. Leo fixes his hair.', 'pull'),
    (4, 'Mia pressed the button.', 'Mia taps the phone with her thumb, tongue out in focus. Leo smiles perfectly at the phone.', 'pushmia'),
    (5, 'Mia did not want tomorrow.', 'In the night, Mia holds the phone down at her side and stares ahead with a flat face. Leo smiles hopefully.', 'pushmia'),
    (6, 'Leo lowered his thumb. Slowly.', 'In the night, Leo holds his thumbs-up half lowered with a nervous smile. Mia stares at him with a flat face, holding the phone.', 'faces'),
]
MORE['movie'] = MORE['movie'] + [
    (0, 'Mia picked the scariest one.', 'Mia grins with excitement and points ahead at the screen. Leo sits relaxed with the popcorn bucket on his lap.', 'pushmia'),
    (1, 'He even yawned.', 'Leo yawns big with one hand over his mouth, the popcorn bucket on his lap. Mia gives him a side look.', 'pushleo'),
    (1, '"Wake me at the scary part."', 'Leo closes his eyes and pretends to sleep with a smug smile, the popcorn bucket on his lap. Mia shakes her head.', 'faces'),
    (2, 'Leo checked behind him. Twice.', 'Leo twists around to look over the back of his red seat with wide eyes, hugging the popcorn bucket. Mia watches the screen calmly.', 'pushleo'),
    (3, 'His popcorn started shaking.', 'Leo\'s hands tremble on the popcorn bucket and pieces bounce out, his eyes huge. Mia calmly eats one piece of popcorn.', 'push'),
    (3, 'Something bright filled the screen.', 'Bright white light from the screen falls on both faces. Leo\'s mouth opens wide, eyes huge, clutching the popcorn bucket. Mia squints.', 'faces'),
    (4, 'The whole theater heard it.', 'Leo sinks low in his red seat with the empty bucket on his head and popcorn all over him. Mia looks left and right, biting her lip not to laugh.', 'pull'),
    (5, 'Leo hugged it like a pillow.', 'Leo hugs the full new popcorn bucket to his chest with both arms, the empty bucket still on his head and popcorn all over him. Mia pats his shoulder.', 'pushleo'),
]
