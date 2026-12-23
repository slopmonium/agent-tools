"""Two-handed hammers. Like all weapons they point along -Z from the right hand, and strike with
the side that faces +X. See body.weapon.Weapon(edges=1) for what the tools have to know."""
import numpy as np

from kit.body.skin import ITEM
from kit.shapes.form import Form, ball, sweep
from kit.shapes.piece import Piece

EIGHT = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8]
FOUR = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 5)[:-1] + np.pi / 4]
## A square with its corners cut off, one unit from the middle to a side.
BLOCK = [(1, -0.62), (1, 0.62), (0.62, 1), (-0.62, 1), (-1, 0.62), (-1, -0.62), (-0.62, -1), (0.62, -1)]


def furnace_hammer(at=0.80, butt=0.31, size=1.0):
    """Its head is a small furnace: a block of iron with fire behind the grates on both flat sides,
    chimneys behind and a heavy face in front. The middle of the head is [at] metres from the hand."""
    middle = np.array([0.0, 0.0, -at])
    plates, bars, fire = (Form().merge(*parts) for parts in (_furnace(), _fittings(), _fire()))
    return [
        Piece(plates.moved(by=middle, scale=size), "grip_r", ITEM, "cut"), Piece(bars.moved(by=middle, scale=size), "grip_r", ITEM),
        Piece(fire.moved(by=middle, scale=size), "grip_r", ITEM), Piece(_shaft(at - 0.085 * size, butt), "grip_r", ITEM),
    ]


def _block(rows, stuff, section=BLOCK, caps=(True, True), shade=1.0):
    """A body along X. Rows are how far along, half its height (Y) and half its width (Z)."""
    n, points = len(section), [(x, high * a, wide * b) for x, high, wide in rows for a, b in section]
    faces = [(row * n + i, row * n + (i + 1) % n, (row + 1) * n + (i + 1) % n, (row + 1) * n + i) for row in range(len(rows) - 1) for i in range(n)]
    faces += [tuple(range(n))] * caps[0] + [tuple(range(len(points) - n, len(points)))[::-1]] * caps[1]
    return Form().add(points, faces, stuff, shade).outward()


def _furnace():
    """The iron: face, neck, the walls around the fire, and what the chimneys stand on."""
    return [
        _block([(0.108, 0.070, 0.078), (0.128, 0.092, 0.104), (0.206, 0.096, 0.108), (0.222, 0.082, 0.094)], "iron"),
        _block([(0.219, 0.066, 0.078), (0.229, 0.062, 0.074)], "metal", caps=(False, True)),
        _block([(-0.118, 0.078, 0.088), (-0.100, 0.084, 0.096), (-0.078, 0.084, 0.096), (-0.077, 0.060, 0.072)], "iron", caps=(True, True)),
        _block([(0.077, 0.060, 0.072), (0.078, 0.084, 0.096), (0.100, 0.084, 0.096), (0.110, 0.072, 0.080)], "iron"),
        # Above and below the grates.
        *(_block([(-0.080, 0.074, 0.013), (0.080, 0.074, 0.013)], "iron", [(1, 1), (-1, 1), (-1, -1), (1, -1)]).moved(by=(0, 0, 0.077 * side)) for side in (-1, 1)),
        _block([(-0.150, 0.050, 0.058), (-0.116, 0.066, 0.076)], "iron"),
    ]


def _fittings():
    """Bands, rivets, the bars of the grates and the chimneys."""
    parts = [
        _block([(0.140, 0.0955, 0.1075), (0.142, 0.1015, 0.1135), (0.156, 0.1020, 0.1140), (0.158, 0.0965, 0.1085)], "trim", caps=(False, False)),
        _block([(-0.108, 0.0835, 0.0955), (-0.106, 0.0890, 0.1010), (-0.094, 0.0890, 0.1010), (-0.092, 0.0840, 0.0960)], "trim", caps=(False, False)),
    ]
    for face in (-1, 1):
        for x in (-0.050, -0.017, 0.017, 0.050): # bars that bulge outward
            path = [(x, 0.066 * face, z) for z in (-0.074, -0.070)] + [(x, (0.080 + 0.006 * np.cos(z * 20)) * face, z) for z in np.linspace(-0.055, 0.055, 5)] + [(x, 0.066 * face, z) for z in (0.070, 0.074)]
            parts.append(sweep(path, [0.004, 0.0066, 0.0070, 0.0070, 0.0070, 0.0070, 0.0070, 0.0066, 0.004], "iron", (0, face, 0), 1.0, FOUR))
        for x in (-0.099, 0.090):
            for z in (-0.050, 0.050):
                parts.append(ball(0.0085, "trim", (x, 0.0885 * face, z), (1, 0.7, 1), 6, 4))
        for x, y in ((0.182, 0.0965),):
            for z in (-0.045, 0.0, 0.045):
                parts.append(ball(0.0080, "metal", (x, y * face, z), (1, 0.7, 1), 6, 4))
    for z, long, wide in ((-0.040, 0.128, 0.0175), (0.0, 0.158, 0.0205), (0.040, 0.112, 0.0175)): # chimneys that bend forward
        path = [(-0.130, 0, z), (-0.140, 0, z), (-0.140 - long * 0.45, 0, z * 1.10), (-0.140 - long * 0.80, 0, z * 1.18 - 0.010), (-0.140 - long * 0.96, 0, z * 1.2 - 0.022), (-0.140 - long, 0, z * 1.2 - 0.025)]
        parts.append(sweep(path, [wide * 0.8, wide, wide, wide * 1.02, wide * 1.30, wide * 1.22], "metal", (0, 1, 0), 1.0, EIGHT))
        ring = np.array(path[2])
        parts.append(sweep([ring + (0.010, 0, 0), ring + (0.008, 0, 0), ring - (0.008, 0, 0), ring - (0.010, 0, 0)], [wide, wide * 1.18, wide * 1.18, wide], "trim", (0, 1, 0), 1.0, EIGHT))
    return parts


def _fire():
    """Embers behind the grates, at the mouths of the chimneys and in a seam around the face."""
    parts = [_block([(-0.078, 0.064, 0.066), (0.0, 0.070, 0.068), (0.078, 0.064, 0.066)], "fire", caps=(False, False))]
    parts.append(_block([(0.1185, 0.0800, 0.0905), (0.1200, 0.0905, 0.1025), (0.1250, 0.0925, 0.1045), (0.1265, 0.0880, 0.1000)], "fire", caps=(False, False)))
    for z, long, wide in ((-0.040, 0.128, 0.0175), (0.0, 0.158, 0.0205), (0.040, 0.112, 0.0175)):
        parts.append(ball(wide * 1.02, "fire", (-0.140 - long * 0.985, 0, z * 1.2 - 0.024), (0.75, 1, 1), 8, 5))
    return parts


def _shaft(top, butt):
    """Wood, bound where hands hold it, with a socket at the head and a weight at the end."""
    form = Form()
    line = lambda *places: np.array([(0, 0, -place) for place in places])
    form.merge(sweep(line(-butt + 0.03, -butt + 0.035, 0.2, top, top + 0.02), [0.010, 0.0155, 0.0165, 0.0165, 0.010], "wood", (0, 1, 0), 1.0, EIGHT))
    steps = 27
    widths = 0.0185 + 0.0014 * np.where(np.arange(steps) % 2 == 0, 1, -1)
    form.merge(sweep(line(*np.linspace(-0.175, 0.105, steps)), widths, "leather", (0, 1, 0), 1.0, EIGHT))
    for place, wide in ((0.112, 0.0235), (-0.182, 0.0235), (0.34, 0.0205), (0.52, 0.0205)):
        form.merge(sweep(line(place - 0.010, place - 0.007, place + 0.007, place + 0.010), [0.016, wide, wide, 0.016], "trim", (0, 1, 0), 1.0, EIGHT))
    form.merge(sweep(line(top - 0.120, top - 0.116, top - 0.050, top - 0.015, top + 0.010), [0.017, 0.0225, 0.0255, 0.036, 0.042], "metal", (0, 1, 0), 1.0, EIGHT))
    form.merge(sweep(line(-butt, -butt + 0.006, -butt + 0.040, -butt + 0.058, -butt + 0.064), [0.012, 0.024, 0.030, 0.021, 0.014], "metal", (0, 1, 0), 1.0, EIGHT))
    return form
