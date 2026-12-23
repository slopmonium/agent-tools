"""A piece of a modelled face: points around the chin, as in kit/parts/head.py, with a colour and a
shading direction for each. An expression moves the points and keeps everything else."""
from dataclasses import dataclass

import numpy as np


@dataclass
class Part:
    points: np.ndarray
    faces: list
    ## sRGB, one for each point.
    colors: np.ndarray
    ## None to be shaded like the head as a whole.
    normals: np.ndarray = None
    ## How wide the ink line around it is, from 0 to 1. One number, or one for each point.
    ink: object = 0.0

    def mirrored(self):
        flip = (-1, 1, 1)
        return Part(self.points * flip, [face[::-1] for face in self.faces], self.colors, None if self.normals is None else self.normals * flip, self.ink)


def joined(parts):
    """All parts as one, with normals for those that have none of their own."""
    from kit.face.surface import soft_normals
    points, faces, colors, normals, inks, first = [], [], [], [], [], 0
    for part in parts:
        points.append(part.points)
        faces += [tuple(first + int(i) for i in face) for face in part.faces]
        colors.append(part.colors)
        normals.append(soft_normals(part.points) if part.normals is None else part.normals)
        inks.append(np.broadcast_to(np.asarray(part.ink, float), len(part.points)))
        first += len(part.points)
    return Part(np.concatenate(points), faces, np.concatenate(colors), np.concatenate(normals), np.concatenate(inks))


def mix(one, two, share):
    """Colours for each point. [share] is a number for each."""
    share = np.clip(np.asarray(share, float), 0, 1)[..., None]
    return np.asarray(one, float) * (1 - share) + np.asarray(two, float) * share


def smooth(low, high, value):
    share = np.clip((np.asarray(value, float) - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def turned(points, faces, way):
    """Faces turned so that their fronts look along [way], one direction for each point."""
    result = []
    for face in faces:
        a, b, c = (points[face[i]] for i in (0, 1, 2))
        ahead = np.cross(b - a, c - a)
        if len(face) == 4:
            ahead = ahead + np.cross(c - a, points[face[3]] - a)
        result.append(tuple(face) if ahead @ way[list(face)].mean(0) >= 0 else tuple(face[::-1]))
    return result
