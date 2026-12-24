"""A very long scarf: wound around the neck, with two ends that stream behind."""
import numpy as np

from kit.body.skin import TORSO, hanging
from kit.body.standard import WAIST, Sheet
from kit.parts.cloth import scarf
from kit.shapes.form import Form, ball, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece


def tails_sheet(bulk, long=1.0, title="scarf", back=0.150):
    """Joints that swing the two ends, one beside the other down the back."""
    b = bulk
    rows = [(0.450, 0.030, 0.012, 0.100 * b)] + [(0.450 - long * share, 0.034 + 0.018 * share, 0.012, back * b + reach) for share, reach in ((0.14, 0.012), (0.32, 0.030), (0.50, 0.046), (0.68, 0.060), (0.84, 0.070), (1.0, 0.078))]
    return Sheet(title, "torso", [90.0, 270.0], [(WAIST + height, *rest) for height, *rest in rows])


def streaming(sheet, stuff="accent", stripe="pale", wide=0.046, shorter=0.84):
    """The part around the neck, a knot in the nape, and the ends with stripes and a fringe."""
    heights, asides, _depths, backs = (np.array([row[i] for row in sheet.outline]) for i in range(4))
    form = Form()
    for side, long in ((1, 1.0), (-1, shorter)):
        def surface(across, along):
            height = heights[0] - WAIST - (heights[0] - heights[-1]) * along * long
            aside = np.interp(height + WAIST, heights[::-1], asides[::-1]) * side
            broad = wide * np.interp(along, [0, 0.10, 0.30, 1.0], [0.50, 0.75, 0.95, 1.15])
            fold = 0.011 * np.cos(across * np.pi * 1.4 + along * 5 * side) * np.interp(along, [0, 0.2, 1], [0.5, 1.0, 1.0])
            return np.stack([aside + across * broad, height + 0.006 * np.sin(across * 6), np.interp(height + WAIST, heights[::-1], backs[::-1]) + fold + 0.010 * side], axis=-1)
        made = lambda _u, v: stripe if 0.880 < v < 0.905 or 0.925 < v < 0.965 else stuff
        form.merge(wrap(Pattern(np.linspace(-1, 1, 9), lines(0, 1, 23, 0.880, 0.905, 0.925, 0.965), made), surface, 0.007, stuff, shade=1.0 if side > 0 else 0.93))
        for across in np.linspace(-0.92, 0.92, 9): # the fringe
            top = surface(np.array([across]), np.array([0.995]))[0]
            form.merge(sweep([top, top + (0, -0.016, 0), top + (0.002 * side, -0.034, 0), top + (0.004 * side, -0.052, 0.001)], [0.003, 0.0060, 0.0062, 0.001], stripe, (0, 0, 1), 0.6, shade=0.96))
    knot = ball(0.034, stuff, (0, 0.452, 0.110), (1.25, 0.95, 0.72), 10, 6, 0.95)
    return [*scarf(stuff), Piece(form, "torso", hanging(sheet)), Piece(knot, "torso", TORSO)]
