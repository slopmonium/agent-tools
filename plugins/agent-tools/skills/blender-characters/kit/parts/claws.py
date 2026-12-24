"""Gauntlets with claws of bone that begin on the back of the hand and leave the fingers free."""
import numpy as np

from kit.body.skin import HAND
from kit.parts.palms import GRIP
from kit.shapes.form import Form, curve, sweep, unit
from kit.shapes.patch import Pattern, wrap
from kit.shapes.piece import Piece, pair

KNUCKLE = GRIP[1] + 0.012
## A claw is thicker than wide, with a sharp inner side.
CLAW = [(-0.62, 0.35), (0.0, 1.0), (0.62, 0.35), (0.42, -0.45), (0.0, -1.05), (-0.42, -0.45)]
ROUND = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
ACROSS = (-0.0265, -0.0010, 0.0245) ## along the handle


def bone_claws(long=0.215, hook=0.052, wide=0.0125, stuff="bone", hide="leather", cord="pale"):
    """Three on each hand, bound to a pad of hide with cord. [long] is how far they reach past the
    knuckles, and [hook] how far they bend toward the palm."""
    claws, cords = Form(), Form()
    for number, z in enumerate(ACROSS):
        reach = long * (1.0, 1.10, 0.92)[number]
        fan = 1.0 + 0.9 * np.linspace(0, 1, 5)
        path = np.array([(0.030, KNUCKLE + 0.070, z * 0.72), (0.047, KNUCKLE + 0.020, z), (0.060, KNUCKLE - reach * 0.32, z * fan[2]),
                         (0.055, KNUCKLE - reach * 0.70, z * fan[3]), (0.060 - hook, KNUCKLE - reach, z * fan[4])])
        line = curve(path, 13)
        share = np.linspace(0, 1, 13)
        widths = wide * np.interp(share, [0, 0.10, 0.30, 0.65, 0.88, 1], [0.55, 1.0, 1.05, 0.74, 0.34, 0.02])
        shades = np.repeat(np.interp(share[1:-1], [0, 0.35, 1], [0.80, 0.94, 1.06]), len(CLAW))
        claws.merge(sweep(line, widths, stuff, (1, 0, 0), 1.15, CLAW, np.concatenate([shades, [0.8, 1.08]])))
    for height, reach in ((KNUCKLE + 0.046, 0.0385), (KNUCKLE + 0.036, 0.0405), (KNUCKLE + 0.008, 0.0455)):
        # Over the claws, down between hand and claws at the sides, and around the palm.
        turn = np.radians(np.linspace(0, 360, 17)[:-1])
        out = np.where(np.cos(turn) > 0, 0.056 + 0.12 * (KNUCKLE + 0.02 - height), 0.021)
        path = np.stack([np.cos(turn) * out, np.full(16, height) + 0.003 * np.sin(turn), np.sin(turn) * reach], axis=-1)
        cords.merge(sweep(path, 0.0042, cord, lambda p: unit(np.array([p[0], 0, p[2]])), 0.9, ROUND, shade=0.94, loop=True))
    return pair(Piece(_pad(hide), "fore_r", HAND), Piece(claws, "fore_r", HAND, "plate"), Piece(cords, "fore_r", HAND))


def _pad(stuff):
    """Thick hide between the claws and the back of the hand."""
    def surface(across, along):
        bulge = np.sqrt(np.clip(1 - (across * 0.86) ** 2, 0, 1))
        x = np.interp(along, [0, 0.45, 1], [0.024, 0.030, 0.034]) * (0.42 + 0.58 * bulge) + 0.004
        return np.stack([x, KNUCKLE + 0.082 - along * 0.090 - 0.006 * (1 - across**2) * along, across * np.interp(along, [0, 1], [0.030, 0.043])], axis=-1)
    return wrap(Pattern(np.linspace(-1, 1, 9), np.linspace(0, 1, 6), stuff), surface, 0.006, back=False)
