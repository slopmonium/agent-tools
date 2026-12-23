"""What is worn over the hands of parts/figure.py, in the coordinates of the forearm. Tight gloves are
the body itself in another stuff."""
import numpy as np

from kit.body.skin import HAND, ROLL, finger
from kit.body.standard import SHOULDER
from kit.parts.palms import FINGERS, GRIP
from kit.shapes.form import Form, Profile, around
from kit.shapes.patch import Pattern, wrap
from kit.shapes.piece import Piece, pair


def gauntlets(bulk, handle=0.018):
    """A steel back and steel over the fingers, for fists."""
    plates = Form()
    for z, size in FINGERS:
        plates.merge(_knuckle(z, size, handle))
    return pair(Piece(_back(), "fore_r", HAND, "plate"), Piece(plates, "fore_r", finger(SHOULDER * bulk), "plate"))


def cuffs(bulk, stuff="leather", border="trim"):
    """The wide ends of gloves. They roll with the hand."""
    rows = Profile([(-0.236, 0.036 * bulk, 0.040 * bulk), (-0.20, 0.037 * bulk, 0.041 * bulk), (-0.13, 0.049 * bulk, 0.053 * bulk), (-0.10, 0.056 * bulk, 0.060 * bulk)])

    def surface(degrees, height):
        return around(degrees, *rows(height)[:2], height)
    form = wrap(Pattern(np.linspace(-180, 180, 17), np.array([-0.236, -0.215, -0.18, -0.145, -0.116, -0.114, -0.10]), lambda _u, v: border if v > -0.115 else stuff), surface, 0.004, "under")
    return pair(Piece(form, "fore_r", ROLL))


def _around_grip(degrees, reach, z):
    """0 is the back of the hand, -90 beyond the handle, -180 the palm."""
    angle = np.radians(degrees)
    return GRIP + np.stack(np.broadcast_arrays(np.cos(angle) * reach, np.sin(angle) * reach, z), axis=-1)


def _back():
    """A plate from the wrist to the knuckles."""
    def surface(across, along):
        bulge = np.sqrt(np.clip(1 - (across * 0.80) ** 2, 0, 1))
        x = np.interp(along, [0, 0.45, 1], [0.021, 0.029, 0.040]) * (0.50 + 0.50 * bulge) + 0.003
        return np.stack([x, -0.218 - along * 0.066 - 0.010 * (1 - across**2) * along, across * np.interp(along, [0, 1], [0.026, 0.040])], axis=-1)
    stuff = lambda across, along: "trim" if along > 0.86 else "metal"
    return wrap(Pattern(np.linspace(-1, 1, 7), np.array([0, 0.3, 0.6, 0.86, 1.0]), stuff), surface, 0.004, back=False)


def _knuckle(z, size, handle):
    """Two plates that follow the finger around the handle."""
    form = Form()
    for start, end in (4, -40), (-46, -92):
        def surface(across, along):
            degrees = start + (end - start) * along
            lean = np.radians(across * 74)
            thick = 0.0128 * size
            return _around_grip(degrees, handle + 0.0115 * size + np.cos(lean) * thick, z + np.sin(lean) * thick * 0.92)
        form.merge(wrap(Pattern(np.linspace(-1, 1, 5), np.linspace(0, 1, 3), "metal"), surface, 0.002, back=False))
    return form
