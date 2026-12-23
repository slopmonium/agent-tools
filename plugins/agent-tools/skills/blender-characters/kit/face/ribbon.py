"""Thin raised shapes that lie on the face along a line: lashes, brows and creases."""
import numpy as np

from kit.shapes.form import unit
from kit.face.part import Part, turned
from kit.face.surface import raised, soft_normals


def ribbon(line, widths, lift, color, ridge=0.0, lean=0.0, ink=0.0, grows=(1.0, 1.0)):
    """[line] is seen from the front, [widths] and [lift] change evenly along it, in metres.
    [ridge] is how far its middle stands out more than its sides, and [lean] moves the ridge to
    one side, from -1 to 1. [color] is one, or one for each point of the line.

    With [ink] it has a back that widens it with the distance, as ink lines do, so that a thin
    shape is still seen from far away. [grows] says by how much of that on its left and right."""
    line = np.asarray(line, float)
    count, share = len(line), np.linspace(0, 1, len(line))
    half = _spread(widths, share) / 2
    lift, ridge = _spread(lift, share), _spread(ridge, share)
    along = np.gradient(line, axis=0)
    aside = np.stack([-along[:, 1], along[:, 0]], 1) / np.linalg.norm(along, axis=1, keepdims=True)
    left, middle, right = (raised(*(line + aside * (half * at)[:, None]).T, by) for at, by in ((1.0, lift), (lean, lift + ridge), (-1.0, lift)))
    points = np.concatenate([left, middle, right])
    normals = soft_normals(points)
    faces = turned(points, [*_strip(0, count, count), *_strip(count, 2 * count, count)], normals)
    paint = np.concatenate([np.broadcast_to(np.asarray(color, float), (count, 3))] * 3)
    if not ink:
        return Part(points, faces, paint, normals)
    out = unit(raised(*(line + aside * 0.001).T, lift) - raised(*(line - aside * 0.001).T, lift))
    points = np.concatenate([points, left, right])
    back = turned(points, _strip(3 * count, 4 * count, count), np.concatenate([-normals, -normals[:2 * count]]))
    full = np.clip(1.6 * half / half.max(), 0, 1) # pointed ends stay pointed
    directions = np.concatenate([normals, out, -out])
    inks = np.concatenate([np.zeros(3 * count), full * ink * grows[0], full * ink * grows[1]])
    return Part(points, faces + back, np.concatenate([paint, paint[:2 * count]]), directions, inks)


def _strip(one, two, count):
    """Faces between two rows of points."""
    return [(one + i, one + i + 1, two + i + 1, two + i) for i in range(count - 1)]


def _spread(values, share):
    values = np.atleast_1d(np.asarray(values, float))
    return np.interp(share, np.linspace(0, 1, len(values)), values)
