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

Limit, written down: the bank has 8 effects, so the arm can run about 8 days before it has nothing new (an effect is not
reused within the last 60 stories). The arm then builds nothing and the run stays plain. More effects must be added
before a win makes it permanent.
"""
import json, os, re, sys
from pathlib import Path

B = Path(__file__).resolve().parents[4]
VERIFIED = B / 'data/mindlore/viewer-test-verified.json'

BANK = {
    'stroop': {
        'title': 'Why This One Word Tricks Your Brain 🎨', 'thumb': 'SAY THE COLOR',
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
                      "small desk, not a warehouse. In 2001, Nelson Cowan looked closer. Without tricks like grouping, the real limit "
                      "is nearer 4. Phone numbers come in chunks for that reason. So you remember numbers best when you fold them "
                      "into fewer pieces."),
        'claims': [
            {'claim': 'The magical number seven, plus or minus two: people hold about 7 items, give or take 2, in immediate memory',
             'who': 'George Miller', 'year': '1956', 'place': 'Harvard University (Psychological Review)', 'paper': 'The magical number seven, plus or minus two: some limits on our capacity for processing information'},
            {'claim': 'The magical number 4 in short-term memory: without grouping or rehearsal the capacity is about 4 chunks',
             'who': 'Nelson Cowan', 'year': '2001', 'place': 'University of Missouri (Behavioral and Brain Sciences)', 'paper': 'The magical number 4 in short-term memory: a reconsideration of mental storage capacity'}],
    },
    'kanizsa': {
        'title': 'Why You See a Triangle That Is Missing 🔺', 'thumb': 'SEE THE TRIANGLE',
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
