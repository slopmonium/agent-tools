"""Things for the right hand. They point along -Z from there with their flat facing +Y, so an edge
leads when they are swung along X. See body.weapon.Weapon for what the tools have to know."""
import numpy as np

from kit.shapes.form import Form, ball, curve, sweep
from kit.shapes.piece import Piece
from kit.body.skin import ITEM

DIAMOND = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def greatsword():
    """1.47 m, for two hands."""
    return [Piece(_blade(), "grip_r", ITEM, "cut"), Piece(Form().merge(_guard(), _handle()), "grip_r", ITEM)]


def _blade():
    """Sharp edges, flat faces, and a channel down the middle that shines."""
    form = Form()
    # Distance, half-width, half-thickness, half-width of the channel.
    rows = [(0.17, 0.040, 0.0130, 0.013), (0.30, 0.040, 0.0130, 0.013), (0.345, 0.062, 0.0125, 0.013), (0.39, 0.060, 0.0125, 0.013), (0.72, 0.0555, 0.0118, 0.0115), (1.06, 0.0535, 0.0105, 0.0085), (1.17, 0.0530, 0.0098, 0.0012), (1.30, 0.0465, 0.0085, 0.001)]
    points = []
    for at, wide, thick, channel in rows:
        deep = thick * (0.45 if channel > 0.002 else 1.0)
        points += [(x, y, -at) for x, y in ((-wide, 0), (-wide * 0.62, thick * 0.80), (-channel, thick), (0, deep), (channel, thick), (wide * 0.62, thick * 0.80),
                                            (wide, 0), (wide * 0.62, -thick * 0.80), (channel, -thick), (0, -deep), (-channel, -thick), (-wide * 0.62, -thick * 0.80))]
    faces, stuff = [], []
    n = 12
    for row in range(len(rows) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((row * n + i, row * n + j, (row + 1) * n + j, (row + 1) * n + i))
            stuff.append("glow" if i in (2, 3, 8, 9) and row < 6 else "blade")
    points.append((0, 0, -1.47))
    tip, last = len(points) - 1, (len(rows) - 1) * n
    faces += [(last + i, last + (i + 1) % n, tip) for i in range(n)] + [tuple(range(n))]
    stuff += ["blade"] * (n + 1)
    return form.add(points, faces, stuff).outward()


def _guard():
    """Two arms that sweep forward, and a crown around the foot of the blade."""
    form = Form()
    flat = (0, 1, 0)
    for side in (-1, 1):
        arm = curve([(0.010 * side, 0, -0.165), (0.070 * side, 0, -0.158), (0.135 * side, 0, -0.176), (0.184 * side, 0, -0.226), (0.196 * side, 0, -0.286)], 11)
        form.merge(sweep(arm, [0.018, 0.024, 0.0235, 0.021, 0.019, 0.0185, 0.018, 0.017, 0.015, 0.011, 0.002], "trim", flat, 0.62))
        curl = curve([(0.128 * side, 0, -0.172), (0.150 * side, 0, -0.148), (0.176 * side, 0, -0.150), (0.178 * side, 0, -0.170)], 7)
        form.merge(sweep(curl, [0.010, 0.011, 0.010, 0.009, 0.008, 0.006, 0.002], "trim", flat, 0.7))
        point = curve([(0.030 * side, 0, -0.175), (0.066 * side, 0, -0.215), (0.074 * side, 0, -0.275), (0.066 * side, 0, -0.330)], 8)
        form.merge(sweep(point, [0.012, 0.016, 0.0165, 0.015, 0.013, 0.010, 0.006, 0.001], "trim", flat, 0.72, DIAMOND))
    for face in (-1, 1):
        spike = curve([(0, 0.014 * face, -0.160), (0, 0.020 * face, -0.200), (0, 0.016 * face, -0.262)], 6)
        form.merge(sweep(spike, [0.014, 0.019, 0.017, 0.013, 0.008, 0.001], "trim", (0, face, 0), 0.5, DIAMOND))
        form.merge(ball(0.017, "glow", (0, 0.020 * face, -0.186), (0.9, 0.55, 1.3), 8, 6, 0.95))
    return form


def _handle():
    form = Form()
    steps = 25
    at = np.linspace(0.172, -0.165, steps)
    path = np.stack([np.zeros(steps), np.zeros(steps), at], axis=-1)
    widths = 0.0165 + 0.0016 * np.where(np.arange(steps) % 2 == 0, 1, -1) * np.interp(np.arange(steps), [0, 2, steps - 3, steps - 1], [0, 1, 1, 0])
    form.merge(sweep(path, widths, "leather", (0, 1, 0)))
    for place, wide in ((0.150, 0.0215), (-0.004, 0.0195), (-0.142, 0.0225)):
        ring = np.array([(0, 0, place + d) for d in (-0.011, -0.007, 0.0, 0.007, 0.011)])
        form.merge(sweep(ring, [0.016, wide * 0.94, wide, wide * 0.94, 0.016], "trim", (0, 1, 0)))
    form.merge(ball(0.028, "trim", (0, 0, 0.192), (1, 0.8, 1.05)), ball(0.0125, "glow", (0, 0, 0.222), (1, 0.9, 0.9), 8, 6, 0.9))
    for turn in range(4):
        angle = np.pi / 4 + turn * np.pi / 2
        out = np.array([np.cos(angle), np.sin(angle) * 0.85, 0])
        form.merge(sweep([out * 0.014 + (0, 0, 0.196), out * 0.026 + (0, 0, 0.214), out * 0.024 + (0, 0, 0.236)], [0.008, 0.0085, 0.001], "trim", out, 0.6, DIAMOND))
    return form


def sword(length=0.86, stuff="blade"):
    """A straight sword for one hand, with a plain guard and a round pommel."""
    rows = [(0.050, 0.021, 0.0055), (0.080, 0.0215, 0.0055), (length * 0.55, 0.0195, 0.0050), (length * 0.86, 0.0170, 0.0042)]
    points = [(x, y, -at) for at, wide, thick in rows for x, y in ((-wide, 0), (0, thick), (wide, 0), (0, -thick))] + [(0, 0, -length)]
    faces = [(row * 4 + i, row * 4 + (i + 1) % 4, row * 4 + 4 + (i + 1) % 4, row * 4 + 4 + i) for row in range(len(rows) - 1) for i in range(4)]
    last = (len(rows) - 1) * 4
    faces += [(last + i, last + (i + 1) % 4, len(points) - 1) for i in range(4)] + [(0, 1, 2, 3)]
    hilt = Form()
    hilt.merge(sweep([(x, 0, -0.050 + 5.5 * x * x) for x in np.linspace(-0.082, 0.082, 9)], [0.006, 0.0095, 0.0085, 0.0095, 0.0110, 0.0095, 0.0085, 0.0095, 0.006], "trim", (0, 1, 0), 0.85))
    path = np.stack([np.zeros(15), np.zeros(15), np.linspace(0.052, -0.048, 15)], axis=-1)
    hilt.merge(sweep(path, 0.0135 + 0.0012 * (np.arange(15) % 2), "leather", (0, 1, 0)), ball(0.017, "trim", (0, 0, 0.060), (1, 0.8, 1), 8, 6))
    return [Piece(Form().add(points, faces, stuff).outward(), "grip_r", ITEM, "cut"), Piece(hilt, "grip_r", ITEM)]
