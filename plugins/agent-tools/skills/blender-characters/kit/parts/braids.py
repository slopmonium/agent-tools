"""Braids: three strands that pass over each other along any line."""
import numpy as np

from kit.shapes.form import Form, curve, sweep, unit

SIX = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]


def braid(path, outward, width, crossings, stuff="hair", loop=False, taper=None, flat=0.62, steps=9):
    """[outward] gives the direction it looks to for a point. [width] is half of its own. Each
    crossing takes [steps] / 3 rings. [taper] gives its width for shares of the way, 0 to 1."""
    rings = int(crossings * steps / 3)
    line = _around(path, rings) if loop else curve(path, rings)
    along = np.arange(rings) / (rings if loop else rings - 1)
    ahead = unit((np.roll(line, -1, 0) - np.roll(line, 1, 0)) if loop else np.gradient(line, axis=0))
    out = np.array([outward(point) for point in line])
    side = unit(np.cross(ahead, out))
    out = unit(np.cross(side, ahead))
    widths = width * (np.ones(rings) if taper is None else np.array([taper(share) for share in along]))
    form = Form()
    for number, shade in enumerate((1.0, 0.90, 1.07)):
        turn = 2 * np.pi * (along * crossings / 3 + number / 3)
        points = line + side * (np.sin(turn) * 0.52 * widths)[:, None] + out * (np.sin(turn * 2) * 0.34 * widths)[:, None]
        # Whole turns only, or a closed braid would not meet itself.
        form.merge(sweep(points, widths * 0.56, stuff, lambda point: outward(point), flat, SIX, shade, loop))
    return form


def _around(path, steps):
    """[steps] points on a closed line through all of [path], evenly far apart."""
    path = np.asarray(path, float)
    fine = curve(np.vstack([path[-2:], path, path[:2]]), (len(path) + 3) * 24 + 1)[48:48 + len(path) * 24 + 1]
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    wanted = np.linspace(0, gone[-1], steps + 1)[:-1]
    return np.stack([np.interp(wanted, gone, fine[:, i]) for i in range(3)], axis=-1)
