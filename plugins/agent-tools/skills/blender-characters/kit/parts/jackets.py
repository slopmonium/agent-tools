"""A short jacket worn open that has slipped off the left shoulder, and wraps to wear under it."""
import numpy as np

from kit.body.skin import SLEEVE, SPINE, smooth
from kit.body.standard import SHOULDER, WAIST
from kit.parts.robes import bodice
from kit.shapes.form import RIBBON, Form, Profile, around, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece


def wraps(outline, top=0.385, low=-0.06, turns=7, stuff="pale", skin="skin"):
    """Strips of cloth wound around the chest and the waist. The skin above them shows."""
    surface, _ = bodice(outline, out=0.010, low=low, top=top)
    bare, pattern = bodice(outline, skin, out=0.003, low=0.28, top=0.490)

    def edge(degrees, along):
        """Each strip lies over the one below, a little slanted."""
        step = (along * turns + 0.55 * np.sin(np.radians(degrees) - 0.5)) % 1.0
        return 0.0050 * (1 - step) ** 1.5
    vs = np.linspace(0, 1, turns * 7 + 1)
    us = np.linspace(-180, 180, 37)
    u, v = np.meshgrid(us, vs)
    shade = 1.0 - 0.17 * np.clip(((v * turns + 0.55 * np.sin(np.radians(u) - 0.5)) % 1.0 - 0.62) / 0.38, 0, 1)
    return [Piece(wrap(pattern, bare), "torso", SPINE), Piece(wrap(Pattern(us, vs, stuff), surface, lift=edge, shade=shade.ravel()), "torso", SPINE)]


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
    return [Piece(form, "torso", SPINE), *_sleeves(b, stuff, border, inside), *_collar(b, collar)]


def _sleeves(b, stuff, border, inside):
    """Wide ones that end in a cuff below the elbow. The left one begins below the shoulder."""
    result = []
    for top, sign in ((0.050, 1), (-0.050, -1)):
        whole = Profile([(0.050, 0.016, 0.020), (0.040, 0.040 * b, 0.045 * b), (-0.01, 0.061 * b, 0.066 * b), (-0.10, 0.064 * b, 0.069 * b), (-0.20, 0.060 * b, 0.064 * b), (-0.28, 0.060 * b, 0.063 * b), (-0.35, 0.064 * b, 0.067 * b), (-0.40, 0.056 * b, 0.059 * b), (-0.44, 0.060 * b, 0.063 * b)])

        def surface(degrees, height, top=top, rows=whole):
            width, depth = rows(height)
            if top < 0: # bunched, because it carries the shoulder too
                width, depth = width + 0.012 * smooth(-0.26, -0.08, height), depth + 0.014 * smooth(-0.26, -0.08, height)
            lean = np.radians(degrees)
            folds = 0.0058 * np.sin(height * 105 + np.sin(lean) * 2.0 + np.cos(lean * 2) * 0.8) * np.interp(height, [-0.40, -0.34, -0.14, -0.05], [0.0, 1, 0.8, 0.1 if top > 0 else 0.6])
            return around(degrees, width + folds, depth + folds, height)
        heights = lines(-0.44, top, 23, -0.392, -0.396, -0.430)
        form = wrap(Pattern(np.linspace(-180, 180, 19), heights, lambda _u, v: border if v < -0.430 else "accent" if v < -0.394 else stuff), surface, 0.005, inside,
                    lambda _u, v: np.where(v < -0.394, 0.004, 0.0))
        piece = Piece(form, "arm_r", SLEEVE)
        result.append(piece if sign > 0 else piece.mirrored())
    return result


def _collar(b, stuff):
    """A thick fold, from the right edge over that shoulder, down across the back, around the left
    arm and back to the front."""
    path = curve([(0.052, 0.140, -0.118), (0.062, 0.230, -0.125), (0.076, 0.345, -0.130), (0.088, 0.435, -0.088), (0.086, 0.486, -0.006), (0.048, 0.492, 0.070), (-0.030, 0.452, 0.104), (-0.106, 0.392, 0.108),
                  (-0.178 * b, 0.350, 0.094), (-0.250 * b, 0.330, 0.002), (-0.192 * b, 0.306, -0.094), (-0.118, 0.264, -0.124), (-0.078, 0.206, -0.132), (-0.056, 0.130, -0.118)], 53)
    along = np.linspace(0, 1, len(path))
    widths = np.interp(along, [0, 0.03, 0.18, 0.40, 0.70, 0.86, 0.97, 1], [0.008, 0.016, 0.028, 0.033, 0.033, 0.027, 0.016, 0.008])
    form = sweep(path, widths, stuff, _outward, 0.34, RIBBON, np.concatenate([np.repeat(0.97 + 0.05 * np.sin(np.arange(51) * 1.7), 6), [1, 1]]))
    shoulder = SHOULDER * b

    def weigh(points):
        result = SPINE(points)
        out, high = smooth(-0.060, -0.175, points[:, 0]), smooth(WAIST + 0.20, WAIST + 0.29, points[:, 1])
        share = out * high * (points[:, 0] > -shoulder * 2)
        return {joint: weight * (1 - share) for joint, weight in result.items()} | {"arm_l": share}
    return [Piece(form, "torso", weigh)]


def _outward(point):
    """Lies flat over the shoulder and stands upright elsewhere."""
    return (point[0] * 0.9, 0.05 + 0.9 * max(point[1] - 0.42, 0) / 0.07, point[2])
