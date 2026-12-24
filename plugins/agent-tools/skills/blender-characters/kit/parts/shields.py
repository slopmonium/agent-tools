"""Shields for the left arm. The hand holds an upright bar and the forearm lies behind the middle, so
the face looks where the back of the hand does."""
import numpy as np

from kit.body.skin import rigid
from kit.shapes.form import RIBBON, Form, Profile, ball, curve, sweep, unit
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece

WIDE = 0.290 ## half of it
TALL = 1.10
TOP = 0.440 ## of its shoulders, above the hand
BAR = np.array([0.010, 0.0, 0.055]) ## where the hand is, seen from the middle of the shield. The elbow comes to its edge, or it could not bend
THICK = 0.022
SIX = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
## From how the shield is drawn (its face to -Z, its top to +Y) to a hanging left arm.
TO_ARM = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], float)
AWAY = np.radians(13) ## the edge at the elbow stands off from the arm this much, for the upper arm and its sleeve
TURNED = np.array([[np.cos(AWAY), 0, -np.sin(AWAY)], [0, 1, 0], [np.sin(AWAY), 0, np.cos(AWAY)]])

_WIDTH = Profile([(0.0, 0.90), (0.10, 0.985), (0.24, 1.0), (0.42, 0.965), (0.58, 0.86), (0.72, 0.68), (0.84, 0.455), (0.94, 0.195), (1.0, 0.012)])


def kite(emblem=None, size=1.0):
    """A tall one with a pointed foot, a carved rim, and planks and straps behind. [emblem] is a
    function that makes a Form on on(x, y, out), which gives places above its field."""
    front, back = _front(), _planks()
    straps, irons = _straps(), _irons()
    relief = _studs()
    if emblem:
        relief.merge(emblem(_on_the_front))
    return [_piece(form, size, finish) for form, finish in ((front, "plate"), (back, "soft"), (relief, "soft"), (irons, "soft"), (straps, "soft"))]


def _piece(form, size, finish):
    return Piece(form.moved(by=-BAR * size, scale=size).moved(turn=TO_ARM @ TURNED), "grip_l", rigid("item_l"), finish)


def _surface(across, along):
    """Bent around the arm, with shoulders that sweep up to a point in the middle."""
    along = np.asarray(along, float)
    x = across * _WIDTH(np.clip(along, 0, 1))[0] * WIDE
    peak = 0.075 * np.clip(1 - np.abs(across), 0, 1) ** 1.5 * np.clip(1 - along / 0.35, 0, 1) ** 2
    y = TOP - TALL * along + peak
    return np.stack(np.broadcast_arrays(x, y, _depth(x, y)), axis=-1)


def _depth(x, y):
    middle = TOP - TALL * 0.5
    return -0.082 * (1 - (x / WIDE) ** 2) - 0.030 * (1 - ((y - middle) / (TALL * 0.5)) ** 2)


def _on_the_front(x, y, out=0.0):
    """A place on the field, this far above it."""
    return np.array([x, y, _depth(x, y) - out])


def _front():
    def made(across, along):
        across = abs(across)
        if across > 0.86 or along < 0.065 or along > 0.925:
            return "trim"
        if across > 0.66 or along < 0.150 or along > 0.800:
            return "cloth"
        return "trim" if across > 0.62 or along < 0.168 or along > 0.782 else "accent"

    def lift(across, along):
        across = np.abs(across)
        rim = (across > 0.855) | (along < 0.066) | (along > 0.924)
        line = ((across > 0.615) & (across < 0.665) & (along > 0.149) & (along < 0.801)) | ((across < 0.665) & (((along > 0.149) & (along < 0.169)) | ((along > 0.781) & (along < 0.801))))
        return np.where(rim, 0.011, np.where(line, 0.005, 0.0))
    us, vs = lines(-1, 1, 19, -0.86, -0.85, -0.66, -0.62, 0.62, 0.66, 0.85, 0.86), lines(0, 1, 23, 0.065, 0.070, 0.150, 0.168, 0.782, 0.800, 0.920, 0.925)
    return wrap(Pattern(us, vs, made), _surface, THICK, "wood", lift)


def _studs():
    """Along the band inside the rim, and a jewel at each corner of the field."""
    form = Form()
    for side in (-1, 1):
        for along in np.linspace(0.20, 0.76, 8):
            form.merge(ball(0.0085, "trim", _surface(np.array([0.755 * side]), np.array([along]))[0], (1, 1, 1), 6, 4))
    for across in (-0.45, 0.0, 0.45):
        form.merge(ball(0.0085, "trim", _surface(np.array([across]), np.array([0.108]))[0], (1, 1, 1), 6, 4))
    foot = _surface(np.array([0.0]), np.array([0.862]))[0]
    return form.merge(ball(0.021, "trim", foot, (0.8, 1.25, 0.6), 8, 4), ball(0.014, "glow", foot + (0, 0, -0.007), (0.8, 1.3, 0.7), 8, 4, 0.9))


def _planks(count=6):
    """The wood behind, with a dark line between two planks."""
    behind = lambda across, along: _surface(across * 0.93, 0.045 + along * 0.90) + (0, 0, THICK + 0.004)
    edges = np.linspace(-1, 1, count + 1)
    us = np.array(sorted({*edges, *(edges[1:-1] - 0.022), *(edges[1:-1] + 0.022), *((edges[1:] + edges[:-1]) / 2)}))
    vs = np.linspace(0, 1, 11)
    u, v = np.meshgrid(us, vs)
    shade = np.where(np.abs(u.ravel()[:, None] - edges[1:-1]).min(1) < 0.001, 0.62, 0.96 + 0.05 * np.sin(np.floor((u.ravel() + 1) * count / 2 + 0.01) * 2.3))
    form = wrap(Pattern(us, vs, "wood"), behind, shade=shade)
    # wrap() takes the bulging side for the outside, and this one is seen from the hollow.
    form.faces = [face[::-1] for face in form.faces]
    return form


def _irons():
    """Bands that hold the planks, with rivets, and the bar for the hand."""
    form = Form()
    for y in (0.245, -0.245):
        reach = 0.80 * WIDE * float(_WIDTH((TOP - y) / TALL)[0])
        path = np.array([(x, y, _depth(x, y) + THICK + 0.007) for x in np.linspace(-reach, reach, 13)])
        form.merge(sweep(path, np.concatenate([[0.015], np.full(11, 0.021), [0.015]]), "iron", (0, 0, 1), 0.28, RIBBON))
        for x in (-0.70, -0.25, 0.25, 0.70):
            form.merge(ball(0.0085, "trim", path[0] * 0 + (x * reach, y, _depth(x * reach, y) + THICK + 0.013), (1, 1, 0.8), 6, 4))
    for way in (-1, 1): # what holds the bar
        foot, end = np.array([BAR[0], 0.092 * way, _depth(BAR[0], 0.0) + THICK]), BAR + (0, 0.066 * way, 0)
        form.merge(sweep(curve([foot, (foot + end) / 2 + (0, 0.010 * way, 0.004), end, end + (0, -0.010 * way, 0)], 7), [0.012, 0.012, 0.0105, 0.010, 0.0105, 0.0115, 0.006], "iron", (1, 0, 0), 1.0, SIX))
    steps = 11
    return form.merge(sweep(np.array([BAR + (0, y, 0) for y in np.linspace(-0.066, 0.066, steps)]), 0.0165 + 0.0012 * np.where(np.arange(steps) % 2 == 0, 1, -1), "leather", (0, 0, 1), 1.0, SIX))


def _straps():
    """Around the forearm."""
    form = Form()
    for x in (-0.055, -0.120):
        low = lambda y: _depth(x, y) + THICK
        path = curve([(x, 0.072, low(0.07)), (x, 0.070, low(0.07) + 0.050), (x, 0.040, BAR[2] + 0.052), (x, 0.0, BAR[2] + 0.066), (x, -0.040, BAR[2] + 0.052), (x, -0.070, low(-0.07) + 0.050), (x, -0.072, low(-0.07))], 15)
        form.merge(sweep(path, np.full(15, 0.0175), "leather", lambda p: unit(np.array([0, p[1], p[2] - 0.02])), 0.20, RIBBON))
    return form


def cradle(on, size=0.155):
    """The emblem of a cradle: a crescent that holds a round light."""
    form, turn = Form(), np.linspace(0, 2 * np.pi, 25)[:-1]
    middle = np.array([0.0, size * 0.26])
    for reach, wide, ends in ((1.0, 0.215, (184, 356)), (1.42, 0.055, (206, 334))): # the crescent, and a thin line that repeats it
        angle = np.radians(np.linspace(*ends, 25))
        path = np.array([on(np.cos(a) * size * reach, np.sin(a) * size * reach + size * 0.12, 0.011) for a in angle])
        form.merge(sweep(path, size * wide * np.maximum(np.sin(np.linspace(0, np.pi, 25)), 0.02) ** 0.8, "trim", (0, 0, -1), 0.42, SIX))
    form.merge(ball(size * 0.42, "glow", on(*middle, 0.010), (1, 1, 0.34), 16, 6, 0.95))
    ring = [on(middle[0] + np.cos(a) * size * 0.47, middle[1] + np.sin(a) * size * 0.47, 0.007) for a in turn]
    return form.merge(sweep(np.array(ring), size * 0.060, "trim", (0, 0, -1), 0.9, SIX, loop=True))
