"""VIEWER TEST opener for MindLore ("does it to you"), 2026-12-21. Idea from studio-private PLATFORM.md "Ideas from Claude";
owner 2026-12-21 1:52 PM CT: "you own all those systems, so do whatever thing you think is the best".

Why: MindLore's leaving map (run 50684899952, 39 Shorts, YouTube audienceWatchRatio, read 2026-12-20) shows 95% still
watching at 3 s, 12% at the end, biggest falls 4.5 to 9 s. A Short in this arm opens with a 2-second test ON the viewer
(a classic illusion or memory test drawn on screen), reveals the answer in the second sentence, then tells the real study.

How it is kept honest:
  * Every effect below is a classic, published effect. Its two claims name real papers ("paper" = the paper's own title);
    the same strict fact check as every MindLore script (story_rules.verify_claims strict) must match them, in the build
    and beforehand in `python viewer_test.py verify` (workflow mindlore-vtest-check). An effect that is not matched is
    never built.
  * The scripts are hand-written and run through the SAME rules as every daily script (story_rules.check, the loop
    ending check, line_quality). No rule is loosened. No AI writes them, so a weak free model cannot break them.
  * It is an A/B arm, never a blanket change: systems/mindlore/rules.yml viewer_test: ab_first_of_run puts ONE test Short
    in each daily run (the first story); the other stories of the same run are the plain arm, so both arms share the run's
    hold-beat setting. systems/mindlore/stations/learn/experiment.py compares the arms on YouTube average percentage
    viewed; systems/shared/adopt.py applies the win rule (5 ripe Shorts per arm, gap of 3 points).

Limit, written down: the bank had 8 effects on go-live and has 22 since 2026-12-21 3:10 PM CT, so the arm can run about
22 days before it has nothing new (an effect is not reused within the last 60 stories). The arm then builds nothing and the
run stays plain. left() counts the unused, source-checked effects; systems/mindlore/status.py flags fewer than 4.
"""
import json, os, re, sys
from pathlib import Path

B = Path(__file__).resolve().parents[4]
VERIFIED = B / 'data/mindlore/viewer-test-verified.json'

BANK = {
    'stroop': {
        'title': 'Why These Color Words Trick Your Brain 🎨', 'thumb': 'SAY THE COLOR',
        'narration': ("Quick, say the color you see, not the word. You read the words first, didn't you? In 1935, John Ridley Stroop "
                      "timed students naming ink colors. When the ink and the word disagreed, they took 74 percent longer. The result? "
                      "Reading is so practiced that your brain does it without asking. Naming a color takes effort, so the word wins "
                      "the race. In 1991, Colin MacLeod reviewed more than 700 studies of this effect. Every one showed the same pull. "
                      "Your eyes see the color, but the word arrives first."),
        'claims': [
            {'claim': 'Naming the ink color of a color word printed in a different color took 74 percent longer than naming plain color patches: interference in serial verbal reactions',
             'who': 'John Ridley Stroop', 'year': '1935', 'place': 'George Peabody College (Journal of Experimental Psychology)', 'paper': 'Studies of interference in serial verbal reactions'},
            {'claim': 'A review of more than 700 Stroop studies: reading the word is automatic and interferes with naming the color, half a century of research on the Stroop effect',
             'who': 'Colin MacLeod', 'year': '1991', 'place': 'University of Toronto (Psychological Bulletin)', 'paper': 'Half a century of research on the Stroop effect: an integrative review'}],
    },
    'muller_lyer': {
        'title': 'Why Two Equal Lines Look Different 📏', 'thumb': 'WHICH IS LONGER',
        'narration': ("Which of these two lines looks longer to you? Measure them: they are exactly the same length. Franz Müller-Lyer "
                      "drew this trick in 1889, and it still works. In 1963, Marshall Segall tested it on people from many societies. "
                      "Americans were fooled the most. People raised without square rooms and straight corners were barely fooled. "
                      "The result? Your brain learned that these angles mean near and far. In 2005, Dale Purves showed the error "
                      "matches what eyes usually meet. Your world taught you to see one line as longer."),
        'claims': [
            {'claim': 'Cultural differences in the perception of geometric illusions: the Müller-Lyer illusion, first drawn in 1889, fooled Americans most and people from some non-Western societies hardly at all',
             'who': 'Marshall Segall', 'year': '1963', 'place': 'Syracuse University (Science)', 'paper': 'Cultural differences in the perception of geometric illusions'},
            {'claim': 'The Müller-Lyer illusion is explained by the statistics of the relationship between images and their real-world sources',
             'who': 'Dale Purves', 'year': '2005', 'place': 'Duke University (Proceedings of the National Academy of Sciences)', 'paper': 'The Müller-Lyer illusion explained by the statistics of image-source relationships'}],
    },
    'ebbinghaus': {
        'title': 'Why One Circle Looks Bigger 🟠', 'thumb': 'WHICH IS BIGGER',
        'narration': ("Which orange circle looks bigger to you? Neither one: both are exactly the same size. In 1995, Salvatore Aglioti "
                      "found something strange about this trick. People's eyes were fooled, but their hands stayed accurate. Reaching "
                      "fingers opened to the true size. The result? Seeing and grabbing use different routes in the brain. Your eyes "
                      "judge size by the neighbors. In 2010, Martin Doherty showed young children are fooled far less than adults. "
                      "Your bigger circle is a habit your brain learned from context."),
        'claims': [
            {'claim': 'Size-contrast illusions such as the Ebbinghaus circles deceive the eye but not the hand: grip opening matched the true size of the disc',
             'who': 'Salvatore Aglioti', 'year': '1995', 'place': 'University of Western Ontario (Current Biology)', 'paper': 'Size-contrast illusions deceive the eye but not the hand'},
            {'claim': 'The Ebbinghaus illusion deceives adults but not young children: context sensitivity develops with age',
             'who': 'Martin Doherty', 'year': '2010', 'place': 'University of Stirling (Developmental Science)', 'paper': 'The Ebbinghaus illusion deceives adults but not young children'}],
    },
    'bouba_kiki': {
        'title': 'Why Everyone Names These Shapes the Same 🔺', 'thumb': 'WHICH IS KIKI',
        'narration': ("Which of these shapes would you call Kiki? Almost everyone points to the spiky one. In 2001, Vilayanur "
                      "Ramachandran and Edward Hubbard tried it. About 95 percent of people gave the same answer. The result? Your "
                      "mouth makes a sharp move for Kiki and a round one for Bouba. Your brain quietly links the sound to the shape. "
                      "In 2006, Daphne Maurer found toddlers already do it. So you never just call a shape Kiki. Your brain matches "
                      "its sound to its edges."),
        'claims': [
            {'claim': 'About 95 percent of people match the name kiki to the spiky shape and bouba to the rounded shape: synaesthesia as a window into perception, thought and language',
             'who': 'Vilayanur Ramachandran', 'year': '2001', 'place': 'University of California, San Diego (Journal of Consciousness Studies)', 'paper': 'Synaesthesia: a window into perception, thought and language'},
            {'claim': 'The shape of boubas: toddlers as well as adults match rounded shapes to rounded sounds, sound-shape correspondences',
             'who': 'Daphne Maurer', 'year': '2006', 'place': 'McMaster University (Developmental Science)', 'paper': 'The shape of boubas: sound-shape correspondences in toddlers and adults'}],
    },
    'ponzo': {
        'title': 'Why the Top Bar Looks Longer 🛤️', 'thumb': 'WHICH IS LONGER',
        'narration': ("Which yellow bar looks longer to you? They are the same length, but the top one wins. In 1963, Richard Gregory "
                      "explained why. Your brain reads the two slanted lines as a road running away. So the top bar seems farther, "
                      "and a farther thing must be bigger. The result? Your eyes stretch it for you. In 1969, Herschel Leibowitz "
                      "tested students in Guam and Pennsylvania. Those raised among long roads and rails were fooled more. Your "
                      "longer bar is only a guess about distance."),
        'claims': [
            {'claim': 'Distortion of visual space as inappropriate constancy scaling: converging lines are read as depth, so the farther-seeming bar is scaled up',
             'who': 'Richard Gregory', 'year': '1963', 'place': 'University of Cambridge (Nature)', 'paper': 'Distortion of visual space as inappropriate constancy scaling'},
            {'claim': 'The Ponzo perspective illusion as a manifestation of space perception: students in Pennsylvania were fooled more than students in Guam',
             'who': 'Herschel Leibowitz', 'year': '1969', 'place': 'Pennsylvania State University (Science)', 'paper': 'Ponzo perspective illusion as a manifestation of space perception'}],
    },
    'digit_span': {
        'title': 'Why Phone Numbers Come in Chunks 🔢', 'thumb': 'REMEMBER THESE',
        'narration': ("Can you remember these numbers after two seconds? Most people lose a few of them. In 1956, George Miller noticed "
                      "the same limit everywhere. People could hold about 7 items, give or take 2. The result? Your short memory is a "
                      "small desk, not a warehouse. In 2001, Nelson Cowan looked closer. Without tricks like chunking, the real limit "
                      "is nearer 4. Phone numbers come in chunks for that reason. So you remember numbers best when you fold them "
                      "into fewer pieces."),
        'claims': [
            {'claim': 'The magical number seven, plus or minus two: people hold about 7 items, give or take 2, in immediate memory',
             'who': 'George Miller', 'year': '1956', 'place': 'Harvard University (Psychological Review)', 'paper': 'The magical number seven, plus or minus two: some limits on our capacity for processing information'},
            {'claim': 'The magical number 4 in short-term memory: without grouping or rehearsal the capacity is about 4 chunks',
             'who': 'Nelson Cowan', 'year': '2001', 'place': 'University of Missouri (Behavioral and Brain Sciences)', 'paper': 'The magical number 4 in short-term memory: a reconsideration of mental storage capacity'}],
    },
    'kanizsa': {
        'title': 'Why You See a Triangle Nobody Drew 🔺', 'thumb': 'SEE THE TRIANGLE',
        'narration': ("Do you see a bright white triangle here? Nobody ever drew one there. Scientists call it an illusory edge. Three "
                      "notched circles are all that is on the screen. "
                      "Your brain fills in the rest. In 1984, Rüdiger von der Heydt recorded single brain cells in monkeys. "
                      "Cells fired at an edge that was missing. The result? Seeing is partly guessing. In 2001, Tai Sing Lee found "
                      "the earliest vision areas build these edges too. Your triangle is the brain's best guess, drawn so well that "
                      "you see it."),
        'claims': [
            {'claim': 'Illusory contours and cortical neuron responses: cells in monkey visual cortex responded to a contour that was not physically present',
             'who': 'Rüdiger von der Heydt', 'year': '1984', 'place': 'University of Zurich (Science)', 'paper': 'Illusory contours and cortical neuron responses'},
            {'claim': 'Dynamics of subjective contour formation in the early visual cortex: the earliest visual areas respond to illusory contours',
             'who': 'Tai Sing Lee', 'year': '2001', 'place': 'Carnegie Mellon University (Proceedings of the National Academy of Sciences)', 'paper': 'Dynamics of subjective contour formation in the early visual cortex'}],
    },
    'jumbled': {
        'title': 'Why You Can Read Scrambled Words 🔀', 'thumb': 'CAN YOU READ THIS',
        'narration': ("Can you read this scrambled sentence? You just did, even with the letters mixed up. Many people believed only "
                      "the first and last letters matter. In 2006, Keith Rayner put that to a test. Readers were about 11 percent "
                      "slower with scrambled middles. Scrambled first letters hurt much more. The result? Your brain does read "
                      "every letter, only very fast. In 2004, Jonathan Grainger showed words are not read as whole shapes. So you "
                      "can read a scrambled sentence, but it costs you."),
        'claims': [
            {'claim': 'Reading words with jumbled letters has a cost: readers were about 11 percent slower when internal letters were transposed, and slower still for first letters',
             'who': 'Keith Rayner', 'year': '2006', 'place': 'University of Massachusetts Amherst (Psychological Science)', 'paper': 'Raeding wrods with jubmled lettres: there is a cost'},
            {'claim': 'Does the human mind read words as a whole: letter position coding shows words are not read as whole shapes',
             'who': 'Jonathan Grainger', 'year': '2004', 'place': 'CNRS and University of Provence (Trends in Cognitive Sciences)', 'paper': 'Does the huamn mnid raed wrods as a wlohe?'}],
    },
    # ---- 2026-12-21 3:10 PM CT: 14 more effects (bank was 8 = about 8 days). Same format, same rules, same strict source
    # check. Numbers said aloud are only those in the claims. Hand-written; no AI wrote them.

    'brightness': {
        'title': 'Why the Same Gray Looks Two Shades ⬜', 'thumb': 'WHICH IS DARKER',
        'narration': ("Which gray square looks darker to you? Neither one: both are exactly the same gray. In 1977, Alan Gilchrist showed "
                      "why. Your brain judges a shade against the surfaces it seems to sit beside. The result? A gray on a dark field "
                      "looks light. The same gray on a light field looks dark. In 1993, Edward Adelson built stronger versions of "
                      "the trick. He showed the answer depends on how your brain reads the lighting. Your darker square is a guess "
                      "about light, not about gray."),
        'claims': [
            {'claim': 'Perceived lightness depends on perceived spatial arrangement: the lightness of a surface is judged against the surfaces it appears to lie beside',
             'who': 'Alan Gilchrist', 'year': '1977', 'place': 'State University of New York at Stony Brook (Science)', 'paper': 'Perceived lightness depends on perceived spatial arrangement'},
            {'claim': 'Perceptual organization and the judgment of brightness: brightness illusions depend on how the scene and its lighting are organized by the viewer',
             'who': 'Edward Adelson', 'year': '1993', 'place': 'Massachusetts Institute of Technology (Science)', 'paper': 'Perceptual organization and the judgment of brightness'}],
    },
    'vert_horiz': {
        'title': 'Why the Tall Line Looks Longer 📐', 'thumb': 'WHICH IS LONGER',
        'narration': ("Which line looks longer to you, tall or flat? Measure them: they are exactly the same length. In 1955, Teodor "
                      "Künnapas took this trick apart. A line that is cut in the middle looks shorter than the line that cuts it. "
                      "The result? An upside-down T fools you more than an L. In 1969, the researchers Avery and Day laid people "
                      "on their sides. The illusion followed the eye, not the room. Your longer line is a habit built into "
                      "your eyes."),
        'claims': [
            {'claim': 'An analysis of the vertical-horizontal illusion: the divided line looks shorter, so the inverted T figure gives a larger illusion than the L figure',
             'who': 'Teodor Künnapas', 'year': '1955', 'place': 'University of Stockholm (Journal of Experimental Psychology)', 'paper': 'An analysis of the vertical-horizontal illusion'},
            {'claim': 'Basis of the horizontal-vertical illusion: with observers lying on their sides the illusion followed the orientation of the lines on the retina',
             'who': 'G. C. Avery and R. H. Day', 'year': '1969', 'place': 'Monash University (Journal of Experimental Psychology)', 'paper': 'Basis of the horizontal-vertical illusion'}],
    },
    'hermann': {
        'title': 'Why Gray Dots Appear in This Grid ⬛', 'thumb': 'SEE THE DOTS',
        'narration': ("Do you see gray dots where the white lines cross? Look straight at one, and it is gone. Ludimar Hermann "
                      "noticed these ghosts in 1870. For a century, textbooks blamed cells in the eye. In 2005, Peter Schiller "
                      "tested that story, and it failed. The result? He argued the dots are made deeper in the brain. In 2008, "
                      "János Geier bent the lines into waves. The dots vanished at once. Your gray dots need straight white "
                      "lines, and science is still working out why."),
        'claims': [
            {'claim': 'The Hermann grid illusion revisited: the grid first described by Ludimar Hermann in 1870 is not explained by the classic retinal ganglion cell theory and points to the cortex',
             'who': 'Peter Schiller', 'year': '2005', 'place': 'Massachusetts Institute of Technology (Perception)', 'paper': 'The Hermann grid illusion revisited'},
            {'claim': 'Straightness as the main factor of the Hermann grid illusion: when the lines are curved into waves the dark spots disappear',
             'who': 'János Geier', 'year': '2008', 'place': 'Stereo Vision Ltd, Budapest (Perception)', 'paper': 'Straightness as the main factor of the Hermann grid illusion'}],
    },
    'necker': {
        'title': 'Why This Cube Keeps Flipping 🧊', 'thumb': 'WHICH FACE IS FRONT',
        'narration': ("Which face of this cube is in front for you? Keep looking: it flips, and the other face jumps forward. Louis "
                      "Necker described it in 1832. The drawing never changes, only your brain's reading of it. The result? Two "
                      "answers fit, so your brain keeps swapping them. In 2004, Gerald Long and Thomas Toppino reviewed the "
                      "research. Tired cells and attention both push the flip. In 2005, Jürgen Kornmeier found the switch "
                      "starts early in vision. The front of this cube is your choice, remade again and again."),
        'claims': [
            {'claim': 'Enduring interest in perceptual ambiguity: alternating views of reversible figures such as the cube described by Louis Necker in 1832 depend on both neural fatigue and attention',
             'who': 'Gerald Long and Thomas Toppino', 'year': '2004', 'place': 'Villanova University (Psychological Bulletin)', 'paper': 'Enduring interest in perceptual ambiguity: alternating views of reversible figures'},
            {'claim': 'The Necker cube, an ambiguous figure disambiguated in early visual processing: brain-wave signs of a reversal appear early in the visual areas',
             'who': 'Jürgen Kornmeier and Michael Bach', 'year': '2005', 'place': 'University of Freiburg (Vision Research)', 'paper': 'The Necker cube—an ambiguous figure disambiguated in early visual processing'}],
    },
    'subitize': {
        'title': 'Why You Know Four Dots Without Counting 🔵', 'thumb': 'HOW MANY DOTS',
        'narration': ("How many dots do you see on each side? The left you knew at once: four. The right you had to count. In 1949, "
                      "the psychologist Kaufman and colleagues named that instant knowing subitizing. The result? Your brain "
                      "sees small numbers the way it sees colors. In 1994, Lana Trick and Zenon Pylyshyn timed it. Up to "
                      "about 4 items cost almost no extra time. Past that, every dot adds a beat. So you see four dots, but "
                      "you count the bigger side one by one."),
        'claims': [
            {'claim': 'The discrimination of visual number: small collections of dots are reported at once and accurately, named subitizing',
             'who': 'E. L. Kaufman', 'year': '1949', 'place': 'Mount Holyoke College (American Journal of Psychology)', 'paper': 'The discrimination of visual number'},
            {'claim': 'Why are small and large numbers enumerated differently: up to about 4 items are enumerated fast with little cost per item, larger numbers must be counted',
             'who': 'Lana Trick and Zenon Pylyshyn', 'year': '1994', 'place': 'University of Western Ontario (Psychological Review)', 'paper': 'Why are small and large numbers enumerated differently? A limited-capacity preattentive stage in vision'}],
    },
    'mental_rotation': {
        'title': 'Why Turning Shapes in Your Head Takes Time 🔄', 'thumb': 'SAME SHAPE?',
        'narration': ("Can you tell if these two shapes are the same? They are, and you had to spin one in your head to be sure. In 1971, "
                      "Roger Shepard and Jacqueline Metzler timed people doing this task. The more one shape was turned, the longer "
                      "the answer took. The result? Your mind rotates a picture at a steady speed, like a real object. In 1975, "
                      "Lynn Cooper found the same with flat random shapes. So you never just see that two shapes match. You "
                      "turn one until it fits."),
        'claims': [
            {'claim': 'Mental rotation of three-dimensional objects: the time to judge that two drawings show the same object rose steadily with the angle between them',
             'who': 'Roger Shepard and Jacqueline Metzler', 'year': '1971', 'place': 'Stanford University (Science)', 'paper': 'Mental rotation of three-dimensional objects'},
            {'claim': 'Mental rotation of random two-dimensional shapes: reaction time rose with the angle of rotation for flat random shapes as well',
             'who': 'Lynn Cooper', 'year': '1975', 'place': 'Stanford University (Cognitive Psychology)', 'paper': 'Mental rotation of random two-dimensional shapes'}],
    },
    'cafe_wall': {
        'title': 'Why These Straight Lines Look Crooked 🧱', 'thumb': 'ARE THEY STRAIGHT',
        'narration': ("Do these gray lines look slanted to you? Every one is perfectly straight and level. In 1979, Richard Gregory "
                      "and Priscilla Heard studied this pattern from a café wall in Bristol. The result? The slant needs the "
                      "thin gray line between the tiles. Make that line very dark or very bright, and the wall goes flat. "
                      "In 2004, Akiyoshi Kitaoka showed which contrasts tilt it which way. Your slanted lines are straight. "
                      "Your brain bends the borders between dark and light."),
        'claims': [
            {'claim': 'Border locking and the Café Wall illusion: the illusion from a café wall in Bristol appears only when the mortar line is neither much darker nor much brighter than the tiles',
             'who': 'Richard Gregory and Priscilla Heard', 'year': '1979', 'place': 'University of Bristol (Perception)', 'paper': 'Border locking and the Café Wall illusion'},
            {'claim': 'Contrast polarities determine the direction of Café Wall tilts',
             'who': 'Akiyoshi Kitaoka', 'year': '2004', 'place': 'Ritsumeikan University (Perception)', 'paper': 'Contrast polarities determine the direction of Café Wall tilts'}],
    },
    'flanker': {
        'title': 'Why Nearby Arrows Slow You Down ➡️', 'thumb': 'WHICH WAY',
        'narration': ("Can you say which way the middle arrow points? You got it, but the others slowed you down. In 1974, Barbara "
                      "and Charles Eriksen ran this test with letters. People were slower when the neighbors called for a "
                      "different answer. The result? Your attention is a spotlight with fuzzy edges. Nearby things leak inside. "
                      "In 1992, Gabriele Gratton found the leak shrinks right after a hard trial. Your brain tightens up. "
                      "So the middle arrow is never alone: its neighbors always get a vote."),
        'claims': [
            {'claim': 'Effects of noise letters upon the identification of a target letter in a nonsearch task: responses were slower when flanking letters called for a different response',
             'who': 'Barbara Eriksen and Charles Eriksen', 'year': '1974', 'place': 'University of Illinois (Perception & Psychophysics)', 'paper': 'Effects of noise letters upon the identification of a target letter in a nonsearch task'},
            {'claim': 'Optimizing the use of information: strategic control of activation of responses, the flanker interference is smaller on the trial after an incompatible trial',
             'who': 'Gabriele Gratton', 'year': '1992', 'place': 'University of Illinois (Journal of Experimental Psychology: General)', 'paper': 'Optimizing the use of information: strategic control of activation of responses'}],
    },
    'navon': {
        'title': 'Why You See the Big Letter First 🔠', 'thumb': 'WHAT LETTER',
        'narration': ("What letter do you see here? You said H, though the screen is full of small S's. In 1977, David Navon timed "
                      "people on it. People named the big letter faster, and the small ones could not slow them down. He called it "
                      "forest before trees. The result? Your brain grabs the whole before the parts. In 2008, Jules Davidoff "
                      "tested the Himba people of Namibia. They went for the small parts first. So the letter you see first is "
                      "a habit of your world."),
        'claims': [
            {'claim': 'Forest before trees: the precedence of global features in visual perception, the large letter was identified faster and was not slowed by the small letters',
             'who': 'David Navon', 'year': '1977', 'place': 'University of Haifa (Cognitive Psychology)', 'paper': 'Forest before trees: the precedence of global features in visual perception'},
            {'claim': 'Local and global processing, observations from a remote culture: the Himba of Namibia showed a local bias, matching by the small parts',
             'who': 'Jules Davidoff', 'year': '2008', 'place': 'Goldsmiths, University of London (Cognition)', 'paper': 'Local and global processing: observations from a remote culture'}],
    },
    'popout': {
        'title': 'Why One Odd Dot Jumps Out at You 🔴', 'thumb': 'FIND THE ODD ONE',
        'narration': ("Can you find the odd dot? You saw it before you even started looking. In 1980, Anne Treisman and Garry "
                      "Gelade timed searches like this one. A target with its own color took the same time among 5 items or 30. "
                      "The result? Your brain checks color everywhere at once. Mix two features, and you must hunt item "
                      "by item. In 1994, Jeremy Wolfe showed those early color maps guide the hunt. You never find the odd "
                      "dot. It finds you."),
        'claims': [
            {'claim': 'A feature-integration theory of attention: a target defined by a single feature such as color is found equally fast in displays of 1, 5, 15 or 30 items, while a conjunction target needs serial search',
             'who': 'Anne Treisman and Garry Gelade', 'year': '1980', 'place': 'University of British Columbia (Cognitive Psychology)', 'paper': 'A feature-integration theory of attention'},
            {'claim': 'Guided Search 2.0, a revised model of visual search: early feature maps such as color guide attention during search',
             'who': 'Jeremy Wolfe', 'year': '1994', 'place': 'Harvard Medical School (Psychonomic Bulletin & Review)', 'paper': 'Guided Search 2.0 A revised model of visual search'}],
    },
    'phi': {
        'title': 'Why Two Blinking Dots Look Like One Moving 💡', 'thumb': 'ONE DOT OR TWO',
        'narration': ("Do you see one dot jumping, or two dots blinking? There are two, and neither one ever moves. Max Wertheimer "
                      "studied this in 1912. The result? Your brain invents the trip between the flashes. In 1976, Paul Kolers "
                      "made the two dots different colors. People saw the color switch in mid-jump. In 2005, Lars Muckli "
                      "scanned people watching it. The visual cortex lit up along the empty path. Your jumping dot is drawn "
                      "by your brain, between two dots that stay put."),
        'claims': [
            {'claim': 'Shape and color in apparent motion: when two alternating flashes differ in color the color is seen to change abruptly in the middle of the illusory path',
             'who': 'Paul Kolers', 'year': '1976', 'place': 'University of Toronto (Vision Research)', 'paper': 'Shape and color in apparent motion'},
            {'claim': 'Primary visual cortex activity along the apparent-motion trace reflects illusory perception: apparent motion, studied by Max Wertheimer in 1912, activates the cortex along the empty path',
             'who': 'Lars Muckli', 'year': '2005', 'place': 'Max Planck Institute for Brain Research (PLoS Biology)', 'paper': 'Primary visual cortex activity along the apparent-motion trace reflects illusory perception'}],
    },
    'dot_compare': {
        'title': 'Why You Can Guess Which Side Has More 🟡', 'thumb': 'WHICH HAS MORE',
        'narration': ("Which side has more dots for you, yellow or blue? Yellow, and you knew without counting. Scientists call "
                      "this your number sense. In 2008, David Burr and John Ross showed it works like seeing color. Stare at "
                      "many dots, and the next group looks smaller. The result? Number is something your eyes feel directly. "
                      "Also in 2008, Justin Halberda tested 14-year-olds. Those with a sharper number sense had done better "
                      "in math since kindergarten. Your guess about more dots is an old, quiet skill."),
        'claims': [
            {'claim': 'A visual sense of number: numerosity adapts like other visual features, after staring at many dots a following group looks less numerous',
             'who': 'David Burr and John Ross', 'year': '2008', 'place': 'University of Florence (Current Biology)', 'paper': 'A visual sense of number'},
            {'claim': 'Individual differences in non-verbal number acuity correlate with maths achievement: number acuity at age 14 matched maths scores back to kindergarten',
             'who': 'Justin Halberda', 'year': '2008', 'place': 'Johns Hopkins University (Nature)', 'paper': 'Individual differences in non-verbal number acuity correlate with maths achievement'}],
    },
    'size_congruity': {
        'title': 'Why a Big 3 Beats a Small 8 in Your Head 🔢', 'thumb': 'WHICH IS BIGGER',
        'narration': ("Which number is bigger, for you? You paused, because the smaller number is drawn larger. In 1982, Avishai "
                      "Henik and Joseph Tzelgov timed this clash. People were slower whenever size on the page fought size in "
                      "value. The result? You cannot switch off a number's meaning, or its looks. In 2000, Luisa Girelli "
                      "tested schoolchildren. First graders felt no clash, but older children did. Reading a value becomes "
                      "automatic with practice. Your bigger number has to win two contests at once."),
        'claims': [
            {'claim': 'Is three greater than five, the relation between physical and semantic size in comparison tasks: comparisons were slower when physical size and numerical value disagreed',
             'who': 'Avishai Henik and Joseph Tzelgov', 'year': '1982', 'place': 'Ben-Gurion University of the Negev (Memory & Cognition)', 'paper': 'Is three greater than five: the relation between physical and semantic size in comparison tasks'},
            {'claim': 'The development of automaticity in accessing number magnitude: the size congruity effect was absent in first graders and appeared in older children',
             'who': 'Luisa Girelli', 'year': '2000', 'place': 'University College London (Journal of Experimental Child Psychology)', 'paper': 'The development of automaticity in accessing number magnitude'}],
    },
    'moses': {
        'title': 'Why You Missed the Wrong Name 📖', 'thumb': 'ANSWER FAST',
        'narration': ("Can you answer this question in two seconds? If you said two, look again: the ark was Noah's, not Moses'. "
                      "In 1981, Thomas Erickson and Mark Mattson asked students this question. Most answered two, though they knew the "
                      "story well. The result? Your brain checks that a word roughly fits, then stops checking. In 1991, Lynne Reder "
                      "and Gail Kusbit found the slip survives a warning. So when a question sounds right, you answer it, "
                      "even when Moses never had an ark."),
        'claims': [
            {'claim': 'From words to meaning, a semantic illusion: asked how many animals of each kind Moses took on the ark, most people answered two although they knew it was Noah',
             'who': 'Thomas Erickson and Mark Mattson', 'year': '1981', 'place': 'University of California, San Diego (Journal of Verbal Learning and Verbal Behavior)', 'paper': 'From words to meaning: a semantic illusion'},
            {'claim': 'Locus of the Moses illusion, imperfect encoding, retrieval, or match: the illusion persisted even when people were warned to look for distorted questions',
             'who': 'Lynne Reder and Gail Kusbit', 'year': '1991', 'place': 'Carnegie Mellon University (Journal of Memory and Language)', 'paper': 'Locus of the Moses illusion: imperfect encoding, retrieval, or match?'}],
    },
}


def mode():
    """systems/mindlore/rules.yml viewer_test: off | ab_first_of_run (the A/B test) | first_of_run (adopted: same build,
    test over). ML_VTEST=<effect key> forces one effect for a test run; ML_VTEST=0 forces it off."""
    try:
        for l in (B / 'systems/mindlore/rules.yml').read_text().splitlines():
            m = re.match(r'\s*viewer_test:\s*([a-z_]+)', l)
            if m: return m.group(1)
    except OSError: pass
    return 'off'


def verified():
    try: return set(k for k, v in json.loads(VERIFIED.read_text()).get('effects', {}).items() if v.get('ok'))
    except Exception: return set()


def pick(history_items):
    """The next effect: verified by the strict fact check, not used in the last 60 stories. None when nothing is left."""
    forced = os.environ.get('ML_VTEST', '')
    if forced == '0': return None
    if forced in BANK: return forced
    if mode() not in ('ab_first_of_run', 'first_of_run'): return None
    used = [i.get('vtest') for i in history_items[-60:] if i.get('vtest')]
    free = [k for k in BANK if k in verified() and k not in used]
    return free[0] if free else None


def left(history_items):
    """How many source-checked effects are still unused in the last 60 stories (the same test pick() applies).
    2026-12-21: the bank watches itself; systems/mindlore/status.py prints this and flags fewer than 4."""
    used = {i.get('vtest') for i in history_items[-60:] if i.get('vtest')}
    ok = verified()
    return {'bank': len(BANK), 'checked_ok': len([k for k in BANK if k in ok]), 'unused': len([k for k in BANK if k in ok and k not in used]),
            'not_checked_yet': sorted(k for k in BANK if k not in ok)}


def story(key):
    """The draft in the same shape the writer returns (public_title, hook, narration, claims, thumb)."""
    e = BANK[key]; nar = re.sub(r'\s+', ' ', e['narration']).strip()
    hook = re.split(r'(?<=[.!?])\s+', nar)[0]
    return {'public_title': e['title'], 'hook': hook, 'narration': nar, 'claims': json.loads(json.dumps(e['claims'])), 'thumb': e['thumb'],
            'sections': [{'title': 'Story', 'narration': nar}]}


def rule_problems(key):
    """The same script rules as every daily MindLore story (no network): story rules, loop ending, line quality, length."""
    sys.path.insert(0, str(B)); sys.path.insert(0, str(Path(__file__).resolve().parent))
    import story_rules, line_quality
    d = story(key); nar = d['narration']; n = len(nar.split()); bad = []
    if not 70 <= n <= 90: bad.append('narration must be 70-90 words (now %d)' % n)
    if len(d['hook'].split()) > 12: bad.append('the hook is longer than 12 words')
    bad += story_rules.check(d, 'mindlore', short=True)
    hook = re.sub(r'[^a-z0-9 ]', '', d['hook'].lower()).strip(); tail = re.sub(r'[^a-z0-9 ]', '', nar[len(d['hook']):].lower())
    if len(hook.split()) >= 4 and hook in tail: bad.append('the ending repeats the opening sentence word for word')
    bad += line_quality.problems(nar, d['hook'])
    if not re.match(r'(Why|How) ', d['public_title']): bad.append('the title must start with Why or How')
    return bad


def verify_all():
    """Strict source check of every effect (needs the network: run on GitHub). Writes data/mindlore/viewer-test-verified.json."""
    sys.path.insert(0, str(B)); import story_rules, datetime
    out = {'checked_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'effects': {}}
    for key in BANK:
        rules = rule_problems(key)
        v, rep = story_rules.verify_claims(story(key), strict=True)
        ok = not rules and not v
        out['effects'][key] = {'ok': ok, 'rules': rules, 'sources': rep, 'source_problems': v}
        print('VIEWER TEST %-12s %s | rules: %s | sources: %s' % (key, 'OK' if ok else 'NOT OK', rules or 'pass', '; '.join(rep)), flush=True)
    VERIFIED.parent.mkdir(parents=True, exist_ok=True); VERIFIED.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'verify': verify_all()
    else:
        for k in BANK: print(k, len(BANK[k]['narration'].split()), rule_problems(k) or 'pass')
