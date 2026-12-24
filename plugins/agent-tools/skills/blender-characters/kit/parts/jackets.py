"""Short jackets worn open, one of which has slipped off the left shoulder, and wraps to wear under it."""
import numpy as np

from kit.body.skin import smooth
from kit.body.standard import SHOULDER, WAIST
from kit.parts import figure, limbs
from kit.parts.robes import bodice
from kit.shapes.form import RIBBON, around, bump, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece


def wraps(outline, bulk, top=0.385, low=-0.06, turns=7, stuff="pale", under_arms=0.080):
    """Strips of cloth wound around the chest and the waist. The shoulders above them are bare, and
    their edge is lower [under_arms], where the skin goes along with a raised arm."""
    def upper(degrees):
        return top - under_arms * smooth(28, 62, np.abs(degrees)) * smooth(165, 125, np.abs(degrees))
    surface, _ = bodice(outline, out=0.010, low=low, top=upper)

    def edge(degrees, along):
        """Each strip lies over the one below, a little slanted."""
        step = (along * turns + 0.55 * np.sin(np.radians(degrees) - 0.5)) % 1.0
        return 0.0050 * (1 - step) ** 1.5
    vs = np.linspace(0, 1, turns * 7 + 1)
    us = np.linspace(-180, 180, 37)
    u, v = np.meshgrid(us, vs)
    shade = 1.0 - 0.17 * np.clip(((v * turns + 0.55 * np.sin(np.radians(u) - 0.5)) % 1.0 - 0.62) / 0.38, 0, 1)
    return [Piece(wrap(Pattern(us, vs, stuff), surface, lift=edge, shade=shade.ravel()), "torso", figure.on_trunk(bulk))]


def slipped(outline, bulk, stuff="cloth", border="trim", inside="lining", collar="accent", hem=0.135):
    """The jacket's body, ending above the waist, both sleeves, and the collar that goes over the
    right shoulder and around the left arm. All of it is one coat, so it has no shoulder on the left."""
    b = bulk
    tops = np.array([(26, 0.375), (42, 0.440), (75, 0.462), (120, 0.462), (165, 0.452), (195, 0.405), (222, 0.350), (250, 0.305), (285, 0.285), (312, 0.255), (336, 0.215)])
    start, end = 26.0, 336.0

    def body(degrees, along):
        top = np.interp(degrees, tops[:, 0], tops[:, 1])
        low = hem - 0.030 * np.cos(np.radians(degrees - 180)) - 0.012 * np.sin(np.radians(degrees * 3))
        height = low + (top - low) * along
        width, depth, back = outline(height)
        loose = np.interp(height, [hem - 0.03, hem + 0.05, 0.30, 0.42, 0.47], [0.036, 0.030, 0.022, 0.015, 0.010])
        chest = 0.013 * np.exp(-((np.abs((degrees + 180) % 360 - 180) - 30) / 25) ** 2 - ((height - 0.33) / 0.055) ** 2)
        folds = 0.0040 * np.sin(np.radians(degrees) * 8 + height * 26) * np.interp(along, [0, 0.3, 1], [1, 0.6, 0.1])
        # The front edges stand away from the chest.
        open_ = 0.014 * (smooth(start + 26, start, degrees) + smooth(end - 26, end, degrees)) * (1 - along * 0.5)
        reach = loose + folds + open_ + chest
        return around(degrees, width + reach, depth + reach, height, back)

    def made(degrees, along):
        return border if min(degrees - start, end - degrees) < 3.5 or along < 0.045 or 0.085 < along < 0.115 else stuff
    form = wrap(Pattern(lines(start, end, 45, start + 3.5, end - 3.5), lines(0, 1, 13, 0.045, 0.085, 0.115), made), body, 0.006, inside)
    return [Piece(form, "torso", figure.on_trunk(b)), *gathered_sleeves(b, stuff, border, inside, (-0.045, 0.010), "accent"), *_collar(b, collar)]


def cropped(outline, bulk, stuff="cloth", border="trim", inside="lining", hem=0.045, gap=20.0, stand=0.520):
    """Ends above the belt with a knitted band, open in front by [gap] degrees to each side, wider
    toward the neck, with a collar that stands up and falls open."""
    b = bulk
    tops = np.array([(0, 0.400), (30, 0.428), (50, 0.446), (75, 0.462), (120, 0.462), (180, 0.462)])

    def edge(along):
        return gap - 4 * np.sin(np.pi * along) + 9 * smooth(0.62, 1.0, along)

    def body(across, along):
        start = edge(along)
        degrees = start + (360 - 2 * start) * across
        turned = np.abs((degrees + 180) % 360 - 180)
        top = np.interp(turned, tops[:, 0], tops[:, 1])
        height = hem + (top - hem) * along
        width, depth, back = outline(height)
        # It bulges over the band, and lies flat on the shoulders.
        loose = np.interp(along, [0, 0.10, 0.13, 0.26, 0.55, 0.85, 1.0], [0.024, 0.024, 0.030, 0.037, 0.028, 0.016, 0.010])
        folds = 0.0036 * np.sin(np.radians(degrees) * 8 + height * 26) * np.interp(along, [0.12, 0.3, 1], [0, 1, 0.1])
        away = 0.010 * smooth(0.10, 0.0, np.minimum(across, 1 - across)) * (1 - along * 0.5)
        reach = loose + folds + away
        return around(degrees, width + reach, depth + reach, height, back)

    def made(across, along):
        return border if min(across, 1 - across) < 0.014 or 0.115 < along < 0.135 else "knit" if along < 0.12 else stuff
    ribs = lambda across, along: np.where(along < 0.12, 0.90 + 0.10 * np.sign(np.sin(across * 260)), 1.0)
    form = wrap(Pattern(lines(0, 1, 49, 0.014, 0.986), lines(0, 1, 17, 0.115, 0.135), made), body, 0.006, inside, shade=ribs)
    rows = np.array([(0.0, 0.098, 0.082, 0.004), (0.35, 0.082, 0.076, 0.006), (0.70, 0.086, 0.084, 0.012), (1.0, 0.098, 0.096, 0.018)])

    def standing(degrees, along):
        turned = np.abs(degrees - 180)
        high = 0.440 + (stand - 0.440 + 0.020 * np.cos(np.radians(turned))) * along - 0.030 * smooth(70, 150, turned) * along
        width, depth, back = (np.interp(along, rows[:, 0], rows[:, i]) for i in (1, 2, 3))
        open_ = 1 + 0.16 * smooth(90, 150, turned) * along
        return around(degrees, width * open_, depth * open_, high, back)
    collar = wrap(Pattern(np.linspace(62, 298, 23), np.array([0, 0.35, 0.70, 0.90, 1.0]), lambda u, v: border if v > 0.9 or u < 68 or u > 292 else stuff), standing, 0.007, inside)
    return [Piece(form, "torso", figure.on_trunk(b)), Piece(collar, "torso", figure.on_trunk(b)), *gathered_sleeves(b, stuff, border, inside)]


def gathered_sleeves(b, stuff="cloth", border="trim", inside="lining", left=(0.085, 0.0), cuffs="knit"):
    """Roomy ones, gathered into a cuff below the elbow. [left] is where the left one begins and how
    much wider it is there, if it has slipped down."""
    cuff = -0.392

    def made(_degrees, place):
        return border if place < -0.436 else cuffs if place < cuff else stuff

    def sleeve(start, slack):
        def ease(degrees, place):
            lean = np.radians(degrees)
            room = np.interp(place, [-0.45, cuff - 0.004, cuff, -0.355, -0.30, -0.20, -0.10, 0.0, 0.08], [0.020, 0.016, 0.014, 0.027, 0.022, 0.017, 0.015, 0.013, 0.011])
            room = room + slack * smooth(-0.24, -0.08, place)
            # Folds where the elbow bends and where the cuff gathers the cloth.
            elbow = 0.0042 * bump(place, -0.265, 0.060) * np.sin(place * 125 + np.cos(lean) * 1.8) * (0.55 - 0.45 * np.cos(lean))
            gathered = 0.0040 * bump(place, -0.362, 0.030) * np.sin(lean * 7)
            return room + elbow + gathered
        return limbs.sleeve(b, ease, start, -0.448, made, inside, lift=lambda _u, v: np.where(v < cuff - 0.002, 0.0035, 0.0), extra=(cuff, cuff - 0.004, -0.436))
    return [sleeve(0.085, 0.0), sleeve(*left).mirrored()]


def _collar(b, stuff):
    """A thick fold, from the right edge over that shoulder, down across the back, around the left
    arm and back to the front."""
    path = curve([(0.052, 0.140, -0.118), (0.062, 0.230, -0.125), (0.076, 0.345, -0.130), (0.088, 0.435, -0.088), (0.086, 0.486, -0.006), (0.048, 0.492, 0.070), (-0.030, 0.452, 0.104), (-0.106, 0.392, 0.108),
                  (-0.178 * b, 0.350, 0.094), (-0.250 * b, 0.330, 0.002), (-0.192 * b, 0.306, -0.094), (-0.122, 0.262, -0.134), (-0.082, 0.204, -0.144), (-0.058, 0.130, -0.130)], 53)
    along = np.linspace(0, 1, len(path))
    widths = np.interp(along, [0, 0.03, 0.18, 0.40, 0.70, 0.86, 0.97, 1], [0.008, 0.016, 0.028, 0.033, 0.033, 0.027, 0.016, 0.008])
    form = sweep(path, widths, stuff, _outward, 0.34, RIBBON, np.concatenate([np.repeat(0.97 + 0.05 * np.sin(np.arange(51) * 1.7), 6), [1, 1]]))
    shoulder, near = SHOULDER * b, figure.on_trunk(b)

    def weigh(points):
        result = near(points)
        out, high = smooth(-0.050, -0.200, points[:, 0]), smooth(WAIST + 0.18, WAIST + 0.32, points[:, 1])
        share = out * high * (points[:, 0] > -shoulder * 2)
        return {joint: weight * (1 - share) for joint, weight in result.items() if joint != "swing_l"} | {"swing_l": result.get("swing_l", 0) * (1 - share) + share}
    return [Piece(form, "torso", weigh)]


def _outward(point):
    """Lies flat over the shoulder and stands upright elsewhere."""
    return (point[0] * 0.9, 0.05 + 0.9 * max(point[1] - 0.42, 0) / 0.07, point[2])
