"""The parts of a figure as solid things, to find how deep they go into each other.

Every part moves with one bone. Around each there is a grid of distances to its surface,
negative inside."""
import hashlib
import os
import pickle
import tempfile

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kit.rig.anatomy import ITEM, JOINED, hangs, owners

CELL, AROUND, APART = 0.012, 0.045, 0.012 ## the grid's cells, how far it goes beyond a part, and points on a surface, in metres


def of(rig, model):
    """Building takes most of a minute, so what was built is kept until the model changes."""
    places = np.array([tuple(vertex.co) for vertex in model.data.vertices], np.float32)
    known = hashlib.sha1(places.tobytes() + open(__file__, "rb").read()).hexdigest()[:16]
    path = os.path.join(tempfile.gettempdir(), f"solids_{known}.pickle")
    if not os.path.exists(path):
        built = Solids(rig, model)
        with open(f"{path}.{os.getpid()}", "wb") as file:
            pickle.dump(built, file)
        os.replace(file.name, path)
        return built
    with open(path, "rb") as file:
        return pickle.load(file)


class Solids:
    """Bones: which bone carries each part, by the part's name. Points: on its surface, seen
    from the bone."""

    def __init__(self, rig, model):
        parts = [_part(rig, bone) for bone in owners(model)]
        places = np.array([tuple(vertex.co) for vertex in model.data.vertices])
        model.data.calc_loop_triangles()
        triangles = np.array([tuple(triangle.vertices) for triangle in model.data.loop_triangles])
        part_of = np.array([parts[triangle[0]] for triangle in triangles])
        self.bones, self.points, self._fields = {}, {}, {}
        for part in sorted(set(part_of) - {""}):
            own = triangles[part_of == part]
            into = np.array(rig.data.bones[part].matrix_local.inverted())
            corners = places[own]
            self.bones[part] = part
            self.points[part] = _moved(into, _spread(corners))
            joined = triangles[np.isin(part_of, _joined(rig, part))]
            self._fields[part] = _Field(corners, places[joined], into)

    def distance(self, part, places):
        """Which of some points, seen from the part's bone, are around it, and how far from its surface."""
        return self._fields[part].read(places)


class _Field:
    def __init__(self, surface, closed, into):
        """Parts alone are open where they meet others. [closed] are all the triangles that
        together enclose the inside. What is nearer to another part's surface belongs to that."""
        low, high = surface.min(axis=(0, 1)) - AROUND, surface.max(axis=(0, 1)) + AROUND
        self.low, self.out = low, np.linalg.inv(into)
        self.size = np.ceil((high - low) / CELL).astype(int) + 1
        grid = low + np.stack(np.meshgrid(*[np.arange(count) for count in self.size], indexing="ij"), axis=-1).reshape(-1, 3) * CELL
        own, every = _tree(surface), _tree(closed)
        away = np.array([own.find_nearest(tuple(point))[3] for point in grid])
        nearest = np.array([every.find_nearest(tuple(point))[3] for point in grid])
        self.values = np.where(_inside(grid, low, self.size, closed) & (away < nearest + 1e-4), -away, away)

    def read(self, places):
        at = (_moved(self.out, places) - self.low) / CELL
        inside = np.flatnonzero(((at >= 0) & (at < self.size - 1)).all(axis=1))
        at = at[inside]
        cell = at.astype(int)
        share = at - cell
        steps = np.array([self.size[1] * self.size[2], self.size[2], 1])
        first, total = cell @ steps, 0.0
        for corner in np.ndindex(2, 2, 2):
            weight = np.prod(np.where(corner, share, 1 - share), axis=1)
            total = total + weight * self.values[first + np.dot(corner, steps)]
        return inside, total


def _joined(rig, part):
    """A part and those it hangs together with. A thing in a hand is on its own."""
    if part == ITEM:
        return [part]
    result = {part}
    for bone in rig.data.bones:
        if bone.parent and bone.use_deform:
            ends = {_part(rig, bone.name), _part(rig, bone.parent.name)} - {"", ITEM}
            if part in ends:
                result |= ends
    return sorted(result)


def _part(rig, bone):
    """Nothing for cloth and hair."""
    if hangs(rig, bone):
        return ""
    first = bone.split("_")[0]
    return bone.replace(first, JOINED.get(first, first), 1)


def _moved(place, points):
    return points @ place[:3, :3].T + place[:3, 3]


def _spread(corners):
    """Points all over some triangles, about evenly."""
    rows = np.linspace(0, 1, 5)
    shares = np.array([(a, b, 1 - a - b) for a in rows for b in rows if a + b < 1.001])
    points = np.einsum("sc,tcx->tsx", shares, corners).reshape(-1, 3)
    _cells, first = np.unique(np.round(points / APART).astype(int), axis=0, return_index=True)
    return points[first]


def _tree(triangles):
    corners = [tuple(point) for point in triangles.reshape(-1, 3)]
    return BVHTree.FromPolygons(corners, [(i, i + 1, i + 2) for i in range(0, len(corners), 3)])


def _inside(grid, low, size, closed):
    """Which cells of a grid a surface encloses. Lines along the axes are quick, and where they
    disagree because of a hole, the winding number decides."""
    votes = sum(_crossed(low, size, _tree(closed), axis) for axis in range(3)).ravel()
    result, open_question = votes == 6, (votes > 0) & (votes < 6)
    result[open_question] = _winding(grid[open_question], closed) > 0.5
    return result


def _crossed(low, size, tree, axis):
    """Counts how often lines went in and not yet out again, from both ends: 2 inside, 0 outside."""
    result = np.zeros(size, int)
    others = [other for other in range(3) if other != axis]
    way = Vector([float(other == axis) for other in range(3)])
    cells = low[axis] + np.arange(size[axis]) * CELL
    for place in np.ndindex(size[others[0]], size[others[1]]):
        origin = low - 1.0
        origin[others] = low[others] + np.array(place) * CELL + 1.3e-4 # not along an edge
        origin, count, total = Vector(origin), np.zeros(size[axis], int), 0
        while (hit := tree.ray_cast(origin, way))[0] is not None:
            step = -1 if hit[1].dot(way) > 0 else 1
            count[cells > hit[0][axis]] += step
            total += step
            origin = hit[0].copy()
            origin[axis] = max(hit[0][axis], origin[axis]) + 1e-4
        line = [0, 0, 0]
        line[axis], line[others[0]], line[others[1]] = slice(None), *place
        result[tuple(line)] = (count > 0).astype(int) + (count - total > 0)
    return result


def _winding(points, triangles, batch=500):
    """How often a surface goes around each point: 1 inside, 0 outside, and in between near a hole."""
    triangles = triangles.astype(np.float32)
    result = np.empty(len(points), np.float32)
    for start in range(0, len(points), batch):
        a, b, c = (triangles[None, :, corner] - points[start:start + batch, None].astype(np.float32) for corner in range(3))
        la, lb, lc = (np.sqrt(np.einsum("ptx,ptx->pt", side, side)) for side in (a, b, c))
        ab, bc, ca = (np.einsum("ptx,ptx->pt", *sides) for sides in ((a, b), (b, c), (c, a)))
        volume = np.einsum("ptx,ptx->pt", a, np.cross(b, c))
        result[start:start + batch] = np.arctan2(volume, la * lb * lc + ab * lc + bc * la + ca * lb).sum(axis=1) / (2 * np.pi)
    return np.abs(result)
