"""A house lantern on a short handle, heavy enough to strike with. Like all weapons it points along
-Z from the right hand."""
import numpy as np

from kit.body.skin import ITEM
from kit.shapes.form import Form, ball, sweep
from kit.shapes.piece import Piece

SIX = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]
EIGHT = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]
BLADE = [(1.0, 0.0), (0.0, 0.34), (-0.6, 0.30), (-0.6, -0.30), (0.0, -0.34)]


def lantern_mace(at=0.43, butt=0.13, size=1.0):
    """The middle of the light is [at] metres from the hand. Six flanges stand around the glass."""
    middle = np.array([0.0, 0.0, -at])
    place = lambda form: form.moved(by=middle, scale=size)
    return [Piece(place(_frame()), "grip_r", ITEM, "cut"), Piece(place(_flanges()), "grip_r", ITEM, "plate"), Piece(place(_light()), "grip_r", ITEM), Piece(_shaft(at - 0.10 * size, butt), "grip_r", ITEM)]


def _turned(rows, stuff, section=SIX, shade=1.0):
    """A turned body. Rows are places along the weapon, away from the hand, and how wide it is."""
    return sweep([(0, 0, -place) for place, _wide in rows], [wide for _place, wide in rows], stuff, (0, 1, 0), 1.0, section, shade)


def _frame():
    """The foot and the roof, with a ring and a spike on top."""
    form = Form()
    form.merge(_turned([(-0.135, 0.016), (-0.130, 0.022), (-0.105, 0.030), (-0.090, 0.060), (-0.074, 0.066), (-0.073, 0.02)], "iron"))
    form.merge(_turned([(0.066, 0.02), (0.067, 0.078), (0.076, 0.080), (0.096, 0.058), (0.122, 0.034), (0.134, 0.026), (0.135, 0.01)], "iron"))
    for place, wide in ((-0.083, 0.0690), (0.0715, 0.0830)):
        form.merge(_turned([(place - 0.006, wide - 0.012), (place - 0.005, wide), (place + 0.005, wide), (place + 0.006, wide - 0.012)], "trim"))
    form.merge(_turned([(0.130, 0.012), (0.132, 0.030), (0.142, 0.030), (0.146, 0.018), (0.166, 0.014), (0.200, 0.002)], "trim"))
    return form


def _flanges():
    """Bent blades from the foot to the roof, so that the lantern strikes like a mace."""
    form = Form()
    for number in range(6):
        turn = np.radians(number * 60)
        out = np.array([np.cos(turn), np.sin(turn), 0.0])
        path = [out * reach + (0, 0, -place) for place, reach in ((-0.082, 0.050), (-0.076, 0.058), (-0.045, 0.074), (0.000, 0.084), (0.040, 0.080), (0.066, 0.066), (0.072, 0.058))]
        side = np.cross((0, 0, -1), out)
        form.merge(sweep(path, [0.006, 0.013, 0.0185, 0.0225, 0.0185, 0.013, 0.006], "metal", side, 1.0, BLADE))
    return form


def _light():
    form = _turned([(-0.075, 0.02), (-0.074, 0.050), (-0.030, 0.056), (0.030, 0.056), (0.066, 0.050), (0.067, 0.02)], "fire", EIGHT)
    return form.merge(ball(0.008, "glow", (0, 0, -0.203), (1, 1, 1), 6, 4))


def _shaft(top, butt):
    form = Form()
    form.merge(_turned([(-butt + 0.020, 0.010), (-butt + 0.025, 0.0150), (top - 0.03, 0.0160), (top, 0.010)], "wood", EIGHT))
    steps = 23
    form.merge(sweep([(0, 0, -place) for place in np.linspace(-0.085, 0.105, steps)], 0.0180 + 0.0014 * np.where(np.arange(steps) % 2 == 0, 1, -1), "leather", (0, 1, 0), 1.0, EIGHT))
    for place, wide in ((0.112, 0.0230), (-0.092, 0.0230), (top - 0.055, 0.0215)):
        form.merge(_turned([(place - 0.009, 0.015), (place - 0.007, wide), (place + 0.007, wide), (place + 0.009, 0.015)], "trim", EIGHT))
    return form.merge(_turned([(-butt - 0.012, 0.008), (-butt - 0.006, 0.020), (-butt + 0.012, 0.025), (-butt + 0.026, 0.017), (-butt + 0.032, 0.010)], "metal", EIGHT))
