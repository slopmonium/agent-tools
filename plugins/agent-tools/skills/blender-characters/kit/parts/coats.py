"""Padded coats, sewn in channels: down the body, and around the arms."""
import numpy as np

from kit.parts import figure, limbs
from kit.parts.robes import bodice
from kit.shapes.form import Form, ball, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece, pair

FOUR = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def quilted(outline, bulk, stuff="cloth", border="trim", channels=22, puff=0.0060, closed_at=17.0, toggles=4, out=0.013):
    """The upper part, from the hips to the neck. One side lies over the other and is closed with
    [toggles] at so many degrees from the front."""
    surface, _ = bodice(outline, out=out, top=0.452)
    step = 360 / channels
    us = lines(-180, 180, channels * 3 + 1, closed_at, closed_at + 3.0)

    def seam(degrees):
        """0 on a seam and 1 between two."""
        return np.abs(np.sin(np.pi * degrees / step)) ** 0.6

    def lift(degrees, along):
        flap = (degrees > closed_at - 0.1) & (degrees < closed_at + 3.1)
        return np.where(flap, puff * 1.25, puff * seam(degrees)) * np.interp(along, [0, 0.9, 1], [1, 1, 0.4])
    vs = np.linspace(0, 1, 15)
    shade = lambda degrees, _along: np.where((degrees > closed_at - 0.1) & (degrees < closed_at + 3.1), 1.0, 0.80 + 0.22 * seam(degrees))
    form = wrap(Pattern(us, vs, lambda degrees, _along: border if closed_at < degrees < closed_at + 3 else stuff), surface, lift=lift, shade=shade)
    pegs = Form()
    for height in np.linspace(0.20, 0.385, toggles):
        on = lambda degrees: surface(np.array([float(degrees)]), np.array([(height + 0.07) / 0.522]))[0] * (1.09, 1, 1.09)
        ends = np.array([on(closed_at - 9), on(closed_at + 1.5), on(closed_at + 12)])
        pegs.merge(sweep(ends, [0.004, 0.005, 0.004], "leather", (0, 0, -1), 0.8, FOUR))
        middle = on(closed_at + 1.5) + (0.001, 0, -0.004)
        pegs.merge(sweep([middle + (0, up, 0) for up in (-0.021, -0.018, 0.0, 0.018, 0.021)], [0.004, 0.0072, 0.0088, 0.0072, 0.004], "pale", (0, 0, -1), 0.9, FOUR))
        pegs.merge(ball(0.006, border, ends[0], (1, 1, 0.6), 6, 4), ball(0.006, border, ends[2], (1, 1, 0.6), 6, 4))
    near = figure.on_trunk(bulk)
    return [Piece(form, "torso", near), Piece(pegs, "torso", near)]


def padded_sleeves(bulk, stuff="cloth", puff=0.0045, channel=0.044, end=-0.475):
    """Sewn in rings, closer around the forearm, where a bracer or a cuff goes over them."""
    seam = lambda place: np.abs(np.sin(np.pi * (place - 0.085) / channel)) ** 0.6

    def ease(_degrees, place):
        return np.interp(place, [-0.36, -0.30], [0.001, 0.010]) + puff * seam(place) * np.interp(place, [-0.36, -0.30], [0.35, 1.0])
    rows = round((0.085 - end) / channel) * 3 + 1
    sleeve = limbs.sleeve(bulk, ease, 0.085, end, stuff, thick=0.0, rows=rows, shade=lambda _degrees, place: 0.80 + 0.22 * seam(place))
    return pair(sleeve)


def quilted_shade(channels):
    """The seams of a robes.gown in as many channels, with 3 columns for each and one more."""
    return lambda across, _along: 0.82 + 0.20 * np.abs(np.sin(np.pi * across * channels)) ** 0.6
