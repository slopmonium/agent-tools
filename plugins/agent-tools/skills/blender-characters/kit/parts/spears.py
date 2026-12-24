"""Spears for the right hand, or both, with a ribbon that swings from them. They point along -Z."""
import numpy as np

from kit.body.skin import ITEM, hanging
from kit.body.standard import HIP_HEIGHT, FOREARM, PALM, SHOULDER, UPPER_ARM, Sheet
from kit.parts.weapons import DIAMOND
from kit.shapes.form import RIBBON, Form, ball, curve, sweep
from kit.shapes.piece import Piece

EIGHT = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]
GRIP_HEIGHT = HIP_HEIGHT + 0.45 - UPPER_ARM - FOREARM - PALM ## where a hanging hand holds it


def winged_spear(ahead=1.12, behind=0.72):
    """A leaf blade between two small wings. [ahead] is where its point is and [behind] its foot, in metres from the hand."""
    neck = ahead - 0.33
    return [Piece(_leaf(neck, ahead), "grip_r", ITEM, "cut"), Piece(_wings(neck), "grip_r", ITEM), Piece(_shaft(neck, behind), "grip_r", ITEM)]


def _leaf(neck, point):
    """Edges along X, with a ridge and a channel that shines."""
    long = point - neck
    rows = [(0.09, 0.013, 0.0110), (0.15, 0.028, 0.0105), (0.27, 0.046, 0.0100), (0.40, 0.0515, 0.0092), (0.58, 0.044, 0.0080), (0.78, 0.029, 0.0062), (0.92, 0.013, 0.0042)]
    points, faces, stuff, n = [], [], [], 8
    for share, wide, thick in rows:
        points += [(x, y, -(neck + long * share)) for x, y in ((-wide, 0), (-wide * 0.42, thick * 0.62), (0, thick), (wide * 0.42, thick * 0.62), (wide, 0), (wide * 0.42, -thick * 0.62), (0, -thick), (-wide * 0.42, -thick * 0.62))]
    for row in range(len(rows) - 1):
        for i in range(n):
            faces.append((row * n + i, row * n + (i + 1) % n, (row + 1) * n + (i + 1) % n, (row + 1) * n + i))
            stuff.append("glow" if i in (1, 2, 5, 6) and 1 <= row <= 3 else "blade")
    points.append((0, 0, -point))
    last = (len(rows) - 1) * n
    faces += [(last + i, last + (i + 1) % n, len(points) - 1) for i in range(n)] + [tuple(range(n))]
    return Form().add(points, faces, stuff + ["blade"] * (n + 1)).outward()


def _wings(neck):
    """Three feathers to each side, swept back from a collar with a jewel."""
    form = Form()
    form.merge(sweep([(0, 0, -(neck + at)) for at in (-0.036, -0.032, -0.010, 0.020, 0.050, 0.054)], [0.010, 0.0185, 0.0205, 0.0185, 0.0150, 0.006], "trim", (0, 1, 0), 1.0, EIGHT))
    for side in (-1, 1):
        for number, (reach, back, wide) in enumerate(((0.155, 0.075, 0.0230), (0.118, 0.108, 0.0200), (0.076, 0.128, 0.0165))):
            # Nearly straight and broad, so that they read as feathers and not as claws.
            start = neck + 0.036 - number * 0.018
            path = curve([(0.008 * side, 0, -start), (reach * 0.42 * side, 0, -(start - back * 0.10)), (reach * 0.80 * side, 0, -(start - back * 0.48)), (reach * side, 0, -(start - back))], 9)
            form.merge(sweep(path, wide * np.array([0.5, 0.74, 0.92, 1.0, 1.0, 0.92, 0.74, 0.44, 0.03]), "trim" if number == 0 else "pale", (0, 1, 0), 0.20, DIAMOND, 1.0 - number * 0.06))
        form.merge(ball(0.0115, "glow", (0, 0.0175 * side, -(neck + 0.008)), (1, 0.6, 1.2), 8, 5, 0.95))
    return form


def _shaft(neck, behind):
    """Wood, wrapped where the hands are, with a weighted foot."""
    form = Form()
    form.merge(sweep([(0, 0, at) for at in (-neck, -neck + 0.01, -0.30, 0.0, 0.30, behind - 0.075, behind - 0.07)], [0.010, 0.0128, 0.0135, 0.0140, 0.0138, 0.0128, 0.010], "wood", (0, 1, 0), 1.0, EIGHT))
    for middle, half in ((0.0, 0.105), (0.34, 0.080)):
        at = np.linspace(middle - half, middle + half, 21)
        form.merge(sweep(np.stack([at * 0, at * 0, at], axis=-1), 0.0158 + 0.0014 * (np.arange(21) % 2), "leather", (0, 1, 0), 1.0, EIGHT))
        for end in (-half - 0.006, half + 0.006):
            form.merge(sweep([(0, 0, middle + end + d) for d in (-0.008, -0.006, 0.006, 0.008)], [0.012, 0.0185, 0.0185, 0.012], "trim", (0, 1, 0), 1.0, EIGHT))
    form.merge(sweep([(0, 0, behind + at) for at in (-0.085, -0.080, -0.060, -0.030, 0.0)], [0.012, 0.0185, 0.0205, 0.0130, 0.001], "trim", (0, 1, 0), 1.0, EIGHT))
    return form


def ribbon_sheet(bulk, at, long=0.52, rows=4, title="ribbon"):
    """Joints that swing a ribbon tied to a weapon, [at] metres from the hand."""
    heights = np.linspace(GRIP_HEIGHT - 0.012, GRIP_HEIGHT - 0.012 - long, rows + 1)
    return Sheet(title, "item_r", [90.0, 270.0], [(height, 0.022, 0.001, 0.0) for height in heights], about=(SHOULDER * bulk, 0.0, -at))


def ribbon(sheet, stuff="accent", wide=0.019):
    """Two ends of a band that is knotted around the shaft."""
    middle, top, low = np.array([0.0, -GRIP_HEIGHT, sheet.about[2]]), sheet.outline[0][0], sheet.outline[-1][0]
    ends, knot = Form(), Form()
    for side, long in ((-1, 1.0), (1, 0.84)):
        share = np.linspace(0, 1, 13)
        path = middle + np.stack([side * (0.006 + 0.020 * share) + 0.006 * np.sin(share * 9 + side), top + 0.004 - (top - low) * long * share, 0.014 * np.sin(share * 7 + side * 0.8)], axis=-1)
        ends.merge(sweep(path, wide * np.interp(share, [0, 0.08, 0.3, 0.95, 1], [0.4, 0.75, 1.0, 1.05, 0.9]), stuff, (0.25 * side, 0, -1), 0.10, RIBBON, 1.0 if side > 0 else 0.92))
    knot.merge(ball(0.0215, stuff, (0, 0, sheet.about[2]), (1.0, 1.0, 0.85), 8, 6, 0.94))
    return [Piece(ends, "grip_r", hanging(sheet)), Piece(knot, "grip_r", ITEM)]
