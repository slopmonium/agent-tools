"""Fur: thick rolls covered in tufts, for collars, cuffs and the tops of boots."""
import numpy as np

from kit.body.skin import ANKLE_CLOTH, ROLL
from kit.shapes.form import Form, curve, sweep, unit
from kit.shapes.piece import Piece, pair

SIX = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
TUFT = [(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, -0.5)]


def roll(path, thick, outward, down, tufts, stuff="fur", loop=False, long=1.5, seed=3):
    """A roll of fur along a line. [outward] gives the way it looks for a point, and [down] where
    its hair falls to. There are [tufts] of them in each of four rows."""
    chance = np.random.default_rng(seed)
    path = np.asarray(path, float)
    thicks = np.broadcast_to(np.asarray(thick, float), len(path))
    form = sweep(path, thicks * 0.86, stuff, outward, 1.0, SIX, 0.93, loop)
    way = (np.roll(path, -1, 0) - np.roll(path, 1, 0)) if loop else np.gradient(path, axis=0)
    ends = len(path) if loop else len(path) - 1
    for row, (lean, reach) in enumerate(((100, 0.75), (58, 0.9), (18, 1.0), (-24, 0.95))):
        for number in range(tufts):
            place = ((number + 0.5 * (row % 2) + chance.uniform(-0.15, 0.15)) / tufts * ends) % ends
            low = int(place)
            high, share = (low + 1) % len(path), place - low
            at, wide = path[low] * (1 - share) + path[high] * share, thicks[low] * (1 - share) + thicks[high] * share
            out, fall = unit(np.asarray(outward(at), float)), np.asarray(down(at), float)
            fall = unit(fall - out * (fall @ out))
            angle = np.radians(lean + chance.uniform(-8, 8))
            root = at + (out * np.cos(angle) - fall * np.sin(angle)) * wide * 0.70
            grows = unit(out * 0.55 + fall * (0.9 + 0.15 * row) + unit(way[low]) * chance.uniform(-0.35, 0.35))
            length = wide * long * reach * chance.uniform(0.85, 1.2)
            tip = root + grows * length
            middle = (root + tip) / 2 + (out * np.cos(angle) - fall * np.sin(angle)) * wide * 0.26
            form.merge(sweep(curve([root, middle, tip], 5), wide * np.array([0.26, 0.40, 0.36, 0.20, 0.01]), stuff, out, 0.55, TUFT, 0.94 + 0.12 * chance.random()))
    return form


def cuffs(bulk, height=-0.165, out=0.048, thick=0.021, stuff="fur"):
    """Around the wrists. They roll with the hand."""
    turn = np.radians(np.linspace(0, 360, 13)[:-1])
    ring = np.stack([np.sin(turn) * out * bulk, np.full(12, height), -np.cos(turn) * out * 1.06 * bulk], axis=-1)
    return pair(Piece(roll(ring, thick, lambda p: (p[0], 0, p[2]), lambda _p: (0, -1, 0), 9, stuff, True, 1.25), "fore_r", ROLL))


def tops(bulk, height=-0.115, out=0.064, thick=0.022, stuff="fur"):
    """Around the calves, where boots end."""
    turn = np.radians(np.linspace(0, 360, 15)[:-1])
    ring = np.stack([np.sin(turn) * out * bulk, np.full(14, height), 0.010 - np.cos(turn) * out * 1.14 * bulk], axis=-1)
    return pair(Piece(roll(ring, thick, lambda p: (p[0], 0, p[2] - 0.010), lambda _p: (0, -1, 0), 11, stuff, True, 1.3), "shin_r", ANKLE_CLOTH))
