"""Cloth tied around the hips: a roll of it, a knot, and ends that hang down. With robes.gown it
makes a flag worn as half a skirt."""
import numpy as np

from kit.body.skin import SPINE, hanging
from kit.shapes.form import RIBBON, Form, ball, curve, sweep
from kit.shapes.piece import Piece


def torn(hem, tears, depth=0.10, seed=1):
    """A ragged hem out of a smooth one: [tears] around the whole circle, narrow and no two alike,
    of up to [depth] metres. Between them the edge hangs a little crooked."""
    chance = np.random.default_rng(seed)
    middles = (np.arange(tears) + chance.uniform(-0.30, 0.30, tears)) * 360 / tears
    deep, wide = depth * chance.uniform(0.25, 1.0, tears) ** 1.8, chance.uniform(2.5, 5.0, tears)
    crooked = chance.uniform(-0.16, 0.16, (tears, 2)) * depth
    places = np.concatenate([middles - wide, middles, middles + wide])
    up = np.concatenate([crooked[:, 0], deep, crooked[:, 1]])
    order = np.argsort(places)
    return lambda degrees: hem(degrees) + np.interp(np.asarray(degrees, float) % 360, places[order] % 360, up[order], period=360)


def tied(bulk, sheet, at=96.0, stuff="accent", ends=((-6, -0.36, 0.030), (12, -0.27, 0.026))):
    """Wound around the hips and knotted [at] so many degrees. [ends] are how many degrees from
    there each hangs, down to which height, and half its width."""
    b = bulk
    place = lambda degrees, height, out=0.0: np.array([np.sin(np.radians(degrees)) * (0.133 * b + 0.012 + out), height, -np.cos(np.radians(degrees)) * (0.112 * b + 0.014 + out)])
    form = Form()
    for turn, (lift, thick) in enumerate(((0.034, 0.021), (0.010, 0.018))):
        angles = np.linspace(0, 360, 37)[:-1]
        path = np.array([place(angle, lift - 0.016 * np.cos(np.radians(angle - at)) + 0.004 * np.sin(np.radians(angle * 4 + turn * 90)), 0.004 * turn) for angle in angles])
        form.merge(sweep(path, thick * (1 + 0.12 * np.sin(np.radians(angles * 7 + turn * 60))), stuff, lambda p: (p[0], 0.0, p[2]), 0.62, shade=1.0 - 0.06 * turn, loop=True))
    knot = place(at, -0.002, 0.014)
    side = np.array([np.cos(np.radians(at)), 0, np.sin(np.radians(at))])
    form.merge(ball(0.030, stuff, knot, (0.85, 1.05, 1.0), 8, 6, 0.96), sweep(curve([knot + (0, 0.032, 0), knot + (0.022, 0.012, -0.006), knot + (0.018, -0.016, 0.006), knot + (0, -0.034, 0)], 7), [0.008, 0.014, 0.017, 0.018, 0.017, 0.014, 0.008], stuff, side, 0.7, shade=1.04))
    tails = Form()
    for turn, low, wide in ends:
        path = curve([knot + (0, -0.012, 0), place(at + turn * 0.4, -0.07, 0.022), place(at + turn * 0.8, low * 0.55, 0.046), place(at + turn, low, 0.060)], 11)
        tails.merge(sweep(path, wide * np.interp(np.linspace(0, 1, 11), [0, 0.15, 0.6, 0.9, 1], [0.4, 0.75, 1.0, 1.05, 0.5]), stuff, lambda p: (p[0], 0, p[2]), 0.13, RIBBON, 0.95))
    return [Piece(form, "hips", SPINE), Piece(tails, "hips", hanging(sheet))]
