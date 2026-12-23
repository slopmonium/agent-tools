"""Teeth and tongue, which are hidden until the mouth opens, and the small shades that say where
nose and lower lip are when seen from the front."""
import numpy as np

from kit.face import lines, paint
from kit.face.expression import CALM
from kit.face.part import Part, turned
from kit.face.ribbon import ribbon
from kit.face.surface import seen_at, soft_normals


def mouth(look, shades, face=CALM):
    lips = lines.lips(look, face)
    return [_teeth(lips, face), _tongue(lips, face), _under_nose(shades), _under_lip(lips, shades), _between_lips(lips)]


def _teeth(lips, face):
    """The upper row. It follows the upper lip and stays behind it."""
    lip = lips.upper
    line = np.concatenate([lip[:0:-1] * (-1, 1), lip]) * (0.96, 1)
    shown = 0.0019 * np.clip(face.open / 0.0040, 0, 1) - 0.0008 * (1 - np.clip(face.open / 0.0040, 0, 1))
    low = line[:, 1] - shown * np.sqrt(np.clip(1 - (line[:, 0] / line[-1, 0]) ** 2, 0, 1)) + 0.0002
    return _sheet(line[:, 0], line[:, 1] + 0.0022, low, 0.0046, paint.TEETH)


def _tongue(lips, face):
    x = np.linspace(-0.0055, 0.0055, 9)
    bottom = lips.lower[0, 1]
    high = bottom + min(face.open * 0.42, 0.0034) - 0.0008 - 45 * x ** 2
    return _sheet(x, high, np.full(9, bottom - 0.0018), 0.0052, paint.TONGUE)


def _sheet(x, high, low, deep, color):
    places = np.concatenate([np.stack([x, high], 1), np.stack([x, low], 1)])
    points = seen_at(*places.T)
    points[:, 2] = points[len(x) // 2, 2] + deep + 16 * places[:, 0] ** 2
    count = len(x)
    faces = [(i, i + 1, count + i + 1, count + i) for i in range(count - 1)]
    normals = soft_normals(points)
    return Part(points, turned(points, faces, normals), np.tile(color, (len(points), 1)), normals)


def _under_nose(shades):
    x = np.linspace(-0.0019, 0.0019, 7)
    return ribbon(np.stack([x, 0.0487 - 60 * x ** 2 + 0.0002], 1), [0.0, 0.0008, 0.0011, 0.0008, 0.0], 0.0002, shades.crease)


def _under_lip(lips, shades):
    x = np.linspace(-0.0030, 0.0030, 7)
    height = lips.lower[0, 1] - 0.0066 + 40 * x ** 2
    return ribbon(np.stack([x, height], 1), [0.0, 0.0006, 0.0008, 0.0006, 0.0], 0.0002, shades.warm)


def _between_lips(lips):
    """A thin line at the edge of the upper lip, which keeps the mouth visible from far away."""
    lip = lips.upper
    line = np.concatenate([lip[:0:-1] * (-1, 1), lip])
    return ribbon(line, [0.0, 0.0004, 0.0005, 0.0004, 0.0], 0.0001, paint.LIP_LINE, ink=0.22)
