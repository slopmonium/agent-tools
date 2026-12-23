"""Hands closed around a handle, in the coordinates of the forearm. The handle runs along Z
where the arm ends, with the thumb toward -Z."""
import numpy as np

from kit.shapes.form import Form, Profile, around, curve, sweep
from kit.shapes.patch import Pattern, wrap
from kit.body.standard import FOREARM, PALM, SHOULDER
from kit.shapes.piece import Piece, pair
from kit.body.skin import HAND, ROLL, THUMB, finger

GRIP = np.array([0.0, -FOREARM - PALM, 0.0])
SIX = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7, endpoint=False)]


FINGERS = [(-0.030, 1.0), (-0.0105, 1.06), (0.0090, 1.0), (0.0275, 0.86)] ## where along the handle, and how large


def hands(bulk, stuff="skin", handle=0.018):
    """Bare, or in gloves of some stuff. [handle] is the radius of what they hold."""
    return pair(*_fist(bulk, stuff, handle))


def gauntlets(bulk, handle=0.018):
    """Gloves with a steel back and steel over the fingers."""
    plates = Form()
    for z, size in FINGERS:
        plates.merge(_knuckle(z, size, handle))
    return pair(*_fist(bulk, "leather", handle), Piece(_back(), "fore_r", HAND, "plate"), Piece(plates, "fore_r", finger(SHOULDER * bulk), "plate"))


def cuffs(bulk, stuff="leather", border="trim"):
    """The wide ends of gloves. They roll with the hand."""
    rows = Profile([(-0.236, 0.036 * bulk, 0.040 * bulk), (-0.20, 0.037 * bulk, 0.041 * bulk), (-0.13, 0.049 * bulk, 0.053 * bulk), (-0.10, 0.056 * bulk, 0.060 * bulk)])

    def surface(degrees, height):
        return around(degrees, *rows(height)[:2], height)
    form = wrap(Pattern(np.linspace(-180, 180, 17), np.array([-0.236, -0.215, -0.18, -0.145, -0.116, -0.114, -0.10]), lambda _u, v: border if v > -0.115 else stuff), surface, 0.004, "under")
    return pair(Piece(form, "fore_r", ROLL))


def _fist(bulk, stuff, handle):
    fingers = Form()
    for index, (z, size) in enumerate(FINGERS):
        fingers.merge(_finger(z, size, handle, stuff, 1.0 - 0.05 * (index % 2)))
    return Piece(_palm(stuff), "fore_r", HAND), Piece(_thumb(stuff, handle), "fore_r", THUMB), Piece(fingers, "fore_r", finger(SHOULDER * bulk))


def _around_grip(degrees, reach, z):
    """0 is the back of the hand, -90 beyond the handle, -180 the palm."""
    angle = np.radians(degrees)
    return GRIP + np.stack(np.broadcast_arrays(np.cos(angle) * reach, np.sin(angle) * reach, z), axis=-1)


def _finger(z, size, handle, stuff, shade):
    thick = 0.0102 * size
    degrees = np.linspace(12, -222, 10)
    path = _around_grip(degrees, handle + thick * 0.95, z + 0.002 * np.sin(np.radians(degrees)))
    # Fuller between the joints than at them.
    widths = thick * np.interp(np.linspace(0, 11, 10), [0, 1, 2, 4, 5, 7, 8, 9, 10, 11], [0.6, 1.0, 1.08, 0.94, 1.04, 0.92, 0.98, 0.92, 0.74, 0.3])
    return sweep(path, widths, stuff, (0, 0, 1), 1.0, SIX, shade)


def _thumb(stuff, handle):
    path = curve([(-0.004, -0.238, -0.018), (-0.024, -0.256, -0.037), (-handle - 0.018, -0.280, -0.038), (-handle - 0.0185, -0.303, -0.024), (-handle - 0.014, -0.316, -0.014)], 9)
    return sweep(path, np.array([0.006, 0.0125, 0.0135, 0.0125, 0.0118, 0.0122, 0.0112, 0.0085, 0.003]), stuff, (-1, 0, -0.3), 0.92, SIX)


def _palm(stuff):
    path = curve([(0.0, -0.212, 0.0), (0.004, -0.235, 0.0), (0.014, -0.262, 0.0), (0.020, -0.288, 0.0), (0.020, -0.302, 0.0)], 7)
    return sweep(path, [0.022, 0.026, 0.031, 0.037, 0.040, 0.038, 0.026], stuff, (1, 0, 0), 0.40, SIX)


def _back():
    """A plate from the wrist to the knuckles."""
    def surface(across, along):
        bulge = np.sqrt(np.clip(1 - (across * 0.80) ** 2, 0, 1))
        x = np.interp(along, [0, 0.45, 1], [0.018, 0.028, 0.037]) * (0.45 + 0.55 * bulge) + 0.002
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
            return _around_grip(degrees, handle + 0.0095 * size + np.cos(lean) * thick, z + np.sin(lean) * thick * 0.92)
        form.merge(wrap(Pattern(np.linspace(-1, 1, 5), np.linspace(0, 1, 3), "metal"), surface, 0.002, back=False))
    return form
