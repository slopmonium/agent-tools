"""Directions a form is shaded by, one for each corner of each face, and soft shadows in its
creases."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kit.shapes.form import unit

## Faces that meet at more than this many degrees stay apart where edges are sharp.
SHARP = 28.0


def corner_normals(form, finish, given=None):
    """[given] is one direction for each point, or None for the form's own."""
    if given is not None:
        return np.concatenate([given[list(face)] for face in form.faces])
    points = form.points
    faces = np.zeros((len(form.faces), 3)) # as long as the face is large
    for i, face in enumerate(form.faces):
        for one, two in zip(face[1:-1], face[2:]):
            faces[i] += np.cross(points[one] - points[face[0]], points[two] - points[face[0]])
    if finish == "cut":
        return _with_sharp_edges(form, faces)
    # Points in the same place count as one, so that seams do not show. Large faces decide
    # how the edges of a plate are shaded.
    _, same = np.unique(np.round(points, 5), axis=0, return_inverse=True)
    same = same.reshape(-1)
    weight = np.linalg.norm(faces, axis=1, keepdims=True) ** (1.0 if finish == "plate" else 0.0)
    totals = np.zeros((same.max() + 1, 3))
    for i, face in enumerate(form.faces):
        for corner, before, after in zip(face, face[-1:] + face[:-1], face[1:] + face[:1]):
            a, b = unit(points[before] - points[corner]), unit(points[after] - points[corner])
            totals[same[corner]] += faces[i] * weight[i] * np.arccos(np.clip(a @ b, -1, 1))
    smooth = unit(totals)[same]
    return np.concatenate([smooth[list(face)] for face in form.faces])


def leaning(form, normals, rounded, share=0.6):
    """[rounded] gives other directions for points, and corners turn toward them by a share."""
    if rounded is None:
        return normals
    corners = np.concatenate([np.array(face) for face in form.faces])
    return unit(normals * (1 - share) + rounded(form.points)[corners] * share)


def _with_sharp_edges(form, faces):
    flat, limit = unit(faces), np.cos(np.radians(SHARP))
    around = {}
    for i, face in enumerate(form.faces):
        for corner in face:
            around.setdefault(corner, []).append(i)
    result = []
    for i, face in enumerate(form.faces):
        for corner in face:
            near = [j for j in around[corner] if flat[i] @ flat[j] > limit]
            result.append(unit(faces[near].sum(0)))
    return np.array(result)


def creases(points, normals, faces, reach=0.035, rays=14):
    """How open the surroundings of each point are, from 0 to 1."""
    tree = BVHTree.FromPolygons([Vector(p) for p in points], faces)
    turn = np.pi * (3 - np.sqrt(5))
    result = np.ones(len(points))
    for i, (point, normal) in enumerate(zip(points, normals)):
        side = unit(np.cross(normal, (0.3, 0.9, 0.1) if abs(normal[1]) < 0.8 else (1, 0, 0)))
        other = np.cross(normal, side)
        start, closed = Vector(point + normal * 0.0015), 0.0
        for ray in range(rays):
            up = 1 - (ray + 0.5) / rays * 0.9
            flat = np.sqrt(1 - up * up)
            way = normal * up + side * np.cos(ray * turn) * flat + other * np.sin(ray * turn) * flat
            hit = tree.ray_cast(start, Vector(way), reach)
            if hit[0] is not None:
                closed += 1 - hit[3] / reach
        result[i] = 1 - closed / rays
    return result
