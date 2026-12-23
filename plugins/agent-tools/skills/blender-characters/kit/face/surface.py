"""The shape of the head without any openings: a skull with brow, cheeks, nose, lips and chin.
Everything else on a face is laid on it by where it is seen from the front."""
import numpy as np

from kit.shapes.form import Profile, around, bump, unit

## Height, half width, depth and how far back the widest place is.
SKULL = Profile([
    (0.0, 0.0050, 0.007, -0.0660), (0.0012, 0.0125, 0.0145, -0.0610), (0.0038, 0.0205, 0.0215, -0.0555), (0.010, 0.0315, 0.034, -0.0445), (0.020, 0.0424, 0.050, -0.031), (0.032, 0.0532, 0.0655, -0.0185),
    (0.046, 0.0640, 0.0770, -0.0095), (0.062, 0.0730, 0.0850, -0.0040), (0.080, 0.0795, 0.0900, -0.0010), (0.095, 0.083, 0.093, 0.0), (0.13, 0.088, 0.099, 0.003),
    (0.165, 0.085, 0.096, 0.005), (0.195, 0.071, 0.080, 0.006), (0.22, 0.044, 0.050, 0.006), (0.232, 0.002, 0.002, 0.006),
])
NOSE = 0.0528 ## the height of its tip
EGG = np.array([0.0, 0.105, 0.012])


def angle_at(x, y):
    """The angle around the head at which it is seen at x from the front."""
    width = SKULL(y)[0]
    return np.degrees(np.arcsin(np.clip(np.asarray(x, float) / width, -0.999, 0.999)))


def on_head(degrees, y):
    width, depth, back = SKULL(y)
    points = around(degrees, width, depth, y, back)
    front = 1 - np.clip((np.abs(degrees) - 70) / 25, 0, 1)
    points[..., 2] -= front * _relief(points[..., 0], np.asarray(y, float))
    return points


def seen_at(x, y):
    """The place that is at x and y when seen from the front."""
    return on_head(angle_at(x, y), y)


def soft_normals(points):
    """As if the head were an egg, so that light falls on it in one clean shape."""
    return unit((points - EGG) * (1.0, 0.62, 0.92))


def raised(x, y, by):
    """Above the skin by some distance, along the soft normals."""
    points = seen_at(x, y)
    return points + soft_normals(points) * np.asarray(by, float)[..., None]


def _relief(x, y):
    """How far things stand out to the front."""
    away = np.abs(x)
    tip = bump(x, 0, 0.0058) * np.interp(y, [NOSE - 0.0075, NOSE - 0.0048, NOSE - 0.0015, NOSE, NOSE + 0.002, NOSE + 0.010, NOSE + 0.024, NOSE + 0.036], [0, 0.0020, 0.0072, 0.0088, 0.0086, 0.0050, 0.0020, 0])
    root = bump(x, 0, 0.0105) * bump(y, NOSE + 0.001, 0.0075) * 0.0022
    sockets = bump(away, 0.034, 0.019) * bump(y, 0.088, 0.016) * 0.0050 + bump(x, 0, 0.022) * bump(y, 0.080, 0.013) * 0.0040
    cheeks = bump(away, 0.043, 0.020) * bump(y, 0.053, 0.017) * 0.0032
    lips = bump(x, 0, 0.0105) * (bump(y, 0.0342, 0.0036) * 0.0030 + bump(y, 0.0262, 0.0034) * 0.0027)
    philtrum = bump(x, 0, 0.012) * bump(y, 0.0415, 0.004) * 0.0008
    under = bump(x, 0, 0.017) * bump(y, 0.0190, 0.0045) * 0.0020
    chin = bump(x, 0, 0.013) * bump(y, 0.0085, 0.0070) * 0.0036
    return tip + root - sockets + cheeks + lips - philtrum - under + chin
