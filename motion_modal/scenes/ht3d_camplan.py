"""How It Ticks 3D camera plan, version 2 (2026-12-22). Pure numbers, no Blender import, so it can be tested anywhere.

WHY (owner, 2026-12-22 5:50 AM CT, after reviewing garage door, differential and pull starter): "I miss the details of
the 3D and the zoom in, zoom out clearly ... It should be always creative, and it should be always different."
Until now every beat was three hard cuts (wide, a fixed closer shot, wide) and each shot drifted only a few centimetres.
Nothing ever travelled IN to the part or back OUT to the whole machine, and every film moved the same way.

Now, for every film that uses ht3d_build.move_cam:
  * the KEY beat (the beat that names the part) has a real push-in on its middle shot and a real pull-back on its last
  * the LAST beat ends on a pull-back to the whole machine
  * every closer shot creeps in instead of sitting still
  * each film has one VISUAL IDEA from IDEAS, and tools/ht3d_variety.py stops the same idea within 6 films
Numbers are factors on what the scene's own shot gives: dist multiplies the camera's distance to the point it looks
at, lens multiplies the lens. "Size on screen" = lens / distance.
"""
import os

IDEAS = ('hero_orbit', 'macro_flyby', 'top_down', 'slow_motion', 'rack_focus', 'start_macro')   # done by the camera, for any scene
SCENE_IDEAS = ('xray', 'cutaway', 'exploded', 'trace_line', 'scale_comparison')                # built inside a scene; the scene must really have it
# 2026-12-28 BIG_CLOSE (owner: "how big the pencil was ... the zoom shows the full screen"): with LOOK v3 every closer shot
# (the 2nd, 4th... shot of a beat) uses a 1.35x longer lens, so the part it talks about fills the screen. HT3D_LOOK=v2/v1: off.
BIG_CLOSE = 1.35 if os.environ.get('HT3D_LOOK', 'v3') == 'v3' else 1.
PUSH_MIN, PULL_MIN = 1.8, 1.4    # the gate's lines: the key push-in and the final pull-back, as size-on-screen ratios
WIDE_TIGHT = .88                  # 2026-12-22 12:26 PM CT: every wide shot stands this much closer (the machine is 14% bigger on screen).
                                  # Why: reviewing the first remade film (differential, render 51060404526) the wide shots still showed
                                  # small parts on a wide empty floor, worst in the first 10 seconds. HT3D_WIDE=v1 gives the old distance.
                                  # It was .78 for 25 minutes: look checks 51135810219 (differential) and 51135815209 (pull starter) at .78
                                  # cut a wheel and the starter's housing off at the frame edge, because a wide machine in a tall frame
                                  # is limited by its WIDTH. .88 sits between 1.0 (no cut) and .78 (cut); it is not yet proven on frames.
                                  # The real gain needs each scene staged for a tall frame (machine turned or stacked); that is per scene.
OPEN_DRIFT = .12                  # the film's very first shot starts this much further out and travels in, so it moves from frame 1


def ss(x):
    x = max(0., min(1., x)); return x * x * (3 - 2 * x)


# CLEAR CLOSE-UPS (owner, 2026-12-23 6:44 AM CT, on the pull starter film: "there is a lighter plastic thing covered the
# camera ... this should be always removed and fully 100% the item what it is talking should be clearly seen").
# When the camera goes in on a part, every see-through cover is fully gone, not see-through. "Close" is measured, not
# guessed: zoom = lens / distance, against the film's widest shot. Under CLEAR_FROM times the widest zoom the cover is
# as the scene made it; from CLEAR_FULL times it is gone; in between it fades. HT3D_CLEAR_CLOSEUPS=0 gives the old films.
CLEAR_FROM, CLEAR_FULL = 1.25, 1.6


def clear_factor(zoom, widest):
    """How much of a see-through cover is left at this zoom: 1 in a wide shot, 0 in a close-up. Pure, tested."""
    if not widest or widest <= 0: return 1.
    return 1. - ss((zoom / widest - CLEAR_FROM) / (CLEAR_FULL - CLEAR_FROM))


def seed_of(topic):
    return sum((i + 1) * ord(c) for i, c in enumerate(str(topic or 'x')))


def factors(bi, n, si, cuts, v, u, key, idea, seed=0, wide=None):
    """One camera sample. bi = beat number of n, si = shot number inside the beat of `cuts`, v = how far through that
    shot (0 to 1), u = how far through the beat, key = the key beat's number. Returns a dict of factors."""
    f = {'dist': 1., 'lens': 1., 'orbit': 0., 'side': 0., 'top': 0., 'fstop': None}
    if wide is None: wide = os.environ.get('HT3D_WIDE', 'v2') != 'v1'
    sign = 1 if seed % 2 else -1
    depth = (.80, .83, .86)[seed % 3]                 # how far the key push goes; differs a little from film to film
    last = bi == n - 1
    if si % 2 and cuts > 1: f['dist'] *= 1 - .10 * ss(v)            # every closer shot creeps in
    if si % 2 and cuts > 1 and not (bi == key and cuts >= 3): f['lens'] *= BIG_CLOSE   # 2026-12-28: close shots fill the screen
    if bi == key and cuts >= 3:
        if si == 1:        # PUSH IN: starts at the wide shot's framing and travels in, past the old fixed close-up
            f['dist'] = 1.39 + (depth - 1.39) * ss(v); f['lens'] = .80 + (1.06 - .80) * ss(v)
        elif si == 2:      # PULL BACK: starts close on the part and travels out to the wide shot
            f['dist'] = .62 + (1. - .62) * ss(v); f['lens'] = 1.30 + (1. - 1.30) * ss(v)
    if wide and not (si % 2):     # wide shots stand closer, so the machine fills the frame (the key push-in keeps its own numbers)
        f['dist'] *= WIDE_TIGHT
        if bi == 0 and si == 0: f['dist'] *= 1 + OPEN_DRIFT * (1 - ss(v))
    if last and si == cuts - 1:   # the film ends by pulling back to the whole machine, over its whole last shot
        w = ss(v)
        f['dist'] *= 1 + .60 * w; f['lens'] *= 1 - .06 * w
    if idea == 'hero_orbit' and last: f['orbit'] = sign * 60. * ss((u - .25) / .75)
    if idea == 'macro_flyby' and bi == key and si == 0:
        f['dist'] *= .55; f['lens'] *= 1.15; f['side'] = sign * (-.30 + .60 * ss(v))
    if idea == 'top_down' and bi == min(2, max(0, n - 2)) and si == 0: f['top'] = 1 - ss(v)   # starts looking straight down, tilts to the shot
    if idea == 'rack_focus':
        if bi == key: f['fstop'] = 2.0
        elif si % 2: f['fstop'] = 3.5
    if idea == 'start_macro' and bi == 0 and si == 0:
        f['dist'] *= .40 + (1. - .40) * ss(v); f['lens'] *= 1.30 + (1. - 1.30) * ss(v)
    return f


def warp(t, t0, t1, idea):
    """slow_motion: scene time inside the key beat's middle third runs at 40% speed, then catches up before the beat
    ends, so the voice and every later beat stay in step. Any other idea: time is untouched."""
    if idea != 'slow_motion' or t1 <= t0 or t <= t0 or t >= t1: return t
    a, b = t0 + (t1 - t0) / 3., t0 + (t1 - t0) * 2. / 3.
    if t <= a: return t
    if t <= b: return a + (t - a) * .4
    slow_end = a + (b - a) * .4
    return slow_end + (t - b) * (t1 - slow_end) / (t1 - b)


def size_ratio(key, n, cuts, idea, seed=0, steps=40):
    """What the gate reads: (push-in ratio in the key beat, pull-back ratio at the end), from the factors alone."""
    def size(bi, si, v, u):
        f = factors(bi, n, si, cuts, v, u, key, idea, seed); base = (1.25 / .72) if (si % 2 and cuts > 1) else 1.
        return base * f['lens'] / f['dist']
    push = [size(key, 1, k / steps, (1 + k / steps) / cuts) for k in range(steps + 1)] if cuts >= 3 else [1.]
    li = cuts - 1
    pull = [size(n - 1, li, k / steps, (li + k / steps) / cuts) for k in range(steps + 1)]
    return max(push) / min(push), max(pull) / min(pull)
