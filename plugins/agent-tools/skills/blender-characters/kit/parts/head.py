"""The head, built around the chin. Eyes, brows and mouth are not modelled but drawn, see gaze.py."""
import numpy as np

from kit.shapes.form import Form, Profile, around, bump, sweep, unit
from kit.body.standard import CHIN, HEAD_SIZE
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece
from kit.body.skin import HEAD, NECK

SKULL = Profile([
    (0.0, 0.013, 0.012, -0.063), (0.008, 0.029, 0.027, -0.052), (0.03, 0.052, 0.058, -0.026), (0.06, 0.071, 0.080, -0.008),
    (0.095, 0.083, 0.093, 0.0), (0.13, 0.088, 0.099, 0.003), (0.165, 0.085, 0.096, 0.005), (0.195, 0.071, 0.080, 0.006),
    (0.22, 0.044, 0.050, 0.006), (0.232, 0.002, 0.002, 0.006),
])


def placed(form):
    """From chin coordinates to the head joint's."""
    return form.moved(by=CHIN, scale=HEAD_SIZE)


def unplaced(points):
    """And back."""
    return (points - CHIN) / HEAD_SIZE


def head():
    """Fine where the features are. The back is left out, because hair always covers it."""
    front = np.concatenate([lines(-118, -40, 7), lines(-32, -10, 5), [-6, -3, 0, 3, 6], lines(10, 32, 5), lines(40, 118, 7)])
    heights = np.concatenate([[0.0, 0.004, 0.010, 0.018], np.linspace(0.026, 0.074, 11), np.linspace(0.084, 0.124, 6), [0.14, 0.16, 0.18, 0.2]])
    form = wrap(Pattern(front, heights, "skin"), _features)
    # Shaded as if it were smooth, so that the light falls on it in one clean shape.
    egg = np.array([0.0, 0.105, 0.012])
    normals = unit((form.points - egg) * (1.0, 0.62, 0.92))
    return [Piece(placed(form), "head", HEAD, face=True, normals=normals), Piece(placed(_ears()), "head", HEAD)]


def _features(degrees, height):
    width, depth, back = SKULL(height)
    at = around(degrees, width, depth, height, back)
    x, front = at[:, 0], np.abs(degrees) < 80
    # From the side, the nose and lips stand out from a face that falls back at the eyes and
    # under the lower lip.
    nose = bump(x, 0.0, 0.0062) * np.interp(height, [0.044, 0.049, 0.054, 0.066, 0.092], [0.0, 0.008, 0.0125, 0.006, 0.0])
    nose = nose + bump(x, 0.0, 0.0075) * np.interp(height, [0.044, 0.049, 0.054, 0.066, 0.084], [0.0, 0.0027, 0.0045, 0.0025, 0.0])
    sockets = bump(np.abs(x), 0.034, 0.017) * bump(height, 0.090, 0.014) * 0.0061 + bump(x, 0.0, 0.030) * bump(height, 0.084, 0.015) * 0.0045
    cheeks = bump(np.abs(x), 0.044, 0.018) * bump(height, 0.054, 0.016) * 0.0022
    lips = bump(x, 0.0, 0.015) * (bump(height, 0.0342, 0.0042) + 0.85 * bump(height, 0.0257, 0.0039)) * 0.0042
    under = bump(x, 0.0, 0.018) * bump(height, 0.0175, 0.0045) * 0.0020
    chin = bump(x, 0.0, 0.014) * bump(height, 0.0085, 0.0075) * 0.0042
    at[:, 2] -= front * (nose - sockets + cheeks + lips - under + chin)
    return at


def _ears():
    form = Form()
    for side in (-1, 1):
        rim = [(0.079, 0.064, 0.004), (0.088, 0.070, 0.014), (0.098, 0.090, 0.024), (0.101, 0.112, 0.024), (0.094, 0.121, 0.008), (0.083, 0.114, -0.002)]
        form.merge(sweep([(x * side, y, z) for x, y, z in rim], [0.004, 0.006, 0.0065, 0.007, 0.006, 0.004], "skin", (side, 0, -0.4)))
        form.merge(sweep([(0.080 * side, 0.068, 0.004), (0.086 * side, 0.09, 0.012), (0.086 * side, 0.115, 0.008)], [0.008, 0.015, 0.009], "skin", (side, 0, -0.5), 0.35, shade=0.88))
    return form


def neck():
    """Reaches up into the head."""
    rows = Profile([(0.42, 0.050, 0.048, 0.004), (0.45, 0.039, 0.041, 0.002), (0.49, 0.034, 0.037, 0.0), (0.55, 0.035, 0.040, -0.004)])

    def surface(degrees, height):
        width, depth, back = rows(height)
        return around(degrees, width, depth, height, back)
    return [Piece(wrap(Pattern(np.linspace(-180, 180, 15), np.linspace(0.42, 0.55, 8), "skin"), surface), "torso", NECK)]
