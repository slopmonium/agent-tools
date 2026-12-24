"""A cape that is split down the middle into two tails, cut like folded wings."""
import numpy as np

from kit.body.skin import TORSO, hanging
from kit.body.standard import WAIST, Sheet
from kit.parts.cloth import pleats
from kit.shapes.form import Form, Profile, around, ball, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece

_ROWS = [(0.455, 0.092, 0.076, 0.010), (0.42, 0.150, 0.104, 0.012), (0.32, 0.178, 0.130, 0.014), (0.12, 0.198, 0.150, 0.022), (-0.12, 0.226, 0.194, 0.034), (-0.36, 0.256, 0.228, 0.050), (-0.62, 0.280, 0.250, 0.064)]


def wing_sheet(bulk, low=-0.52, title="cape"):
    """Joints that swing both. There is no column in the middle, so that they can part."""
    rows = Profile([(height, width * bulk, depth * bulk, back) for height, width, depth, back in _ROWS])
    heights = np.linspace(0.34, low, 6)
    return Sheet(title, "torso", [106.0, 134.0, 160.0, 200.0, 226.0, 254.0], [(WAIST + height, *(float(value) for value in rows(height))) for height in heights])


def wings(bulk, sheet, stuff="navy", inside="accent", tips="pale", border="trim", feathers=5):
    """Each ends in long feathers, the outer ones lowest."""
    rows = Profile([(height, width * bulk, depth * bulk, back) for height, width, depth, back in _ROWS])
    low = sheet.outline[-1][0] - WAIST
    cape = Form()

    def end(across):
        """How low it reaches, from the middle of the back (0) to the side (1)."""
        across = np.clip(across, 0, 1)
        fall = np.interp(across, [0, 0.25, 0.62, 0.85, 1.0], [0.60, 0.82, 1.0, 0.86, 0.58])
        notch = np.abs(np.sin(np.pi * (across * feathers))) ** 0.55
        return 0.455 + (low - 0.455) * (fall - 0.115 * (1 - notch))

    def surface(across, along):
        height = 0.455 + (end(across) - 0.455) * along
        down = np.clip((0.455 - height) / (0.455 - low), 0, 1)
        # They part toward the hem, and close in from the sides.
        inner, outer = 178.5 - 14.0 * down - 12.0 * down**2, 94 + 9 * down
        degrees = inner + (outer - inner) * across
        width, depth, back = rows(height)
        fold = 1 + pleats(degrees, 9, 0.6) * (0.012 + 0.075 * down)
        return around(degrees, width * fold, depth * fold, height, back)

    def made(across, along):
        if along > 0.965 or across > 0.965 or across < 0.022 and along > 0.10:
            return border
        return tips if along > 0.86 else stuff
    us = np.array(sorted({*np.linspace(0, 1, feathers * 6 + 1), 0.022, 0.965}))
    seam = lambda across, along: 1.0 - 0.22 * (1 - np.abs(np.sin(np.pi * across * feathers)) ** 0.5) * np.interp(along, [0, 0.35, 0.7], [0, 0.4, 1.0])
    half = wrap(Pattern(us, lines(0, 1, 17, 0.86, 0.965), made), surface, 0.007, inside, shade=seam)
    cape.merge(half, half.mirrored())
    clasps = Form()
    for side in (-1, 1):
        at = np.array([0.114 * bulk * side, 0.424, -0.052])
        clasps.merge(ball(0.019, "trim", at, (1, 1, 0.5), 10, 4), ball(0.011, "glow", at + (0, 0, -0.007), (1, 1, 0.6), 8, 4, 0.85))
        band = curve([at, (0.146 * bulk * side, 0.448, 0.002), (0.116 * bulk * side, 0.462, 0.060)], 9)
        clasps.merge(sweep(band, [0.006, 0.013, 0.015, 0.016, 0.017, 0.017, 0.016, 0.013, 0.005], stuff, lambda p: (p[0], 0.4, p[2]), 0.45, shade=0.95))
    return [Piece(cape, "torso", hanging(sheet)), Piece(clasps, "torso", TORSO)]
