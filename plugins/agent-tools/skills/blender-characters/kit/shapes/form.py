"""Shapes as plain points and faces. Knows nothing of Blender.

Coordinates are the figure's: metres, Y up, it looks along -Z and has its right hand at +X.
Angles go around the Y axis in degrees, from the front toward +X.
"""
import numpy as np

ROUND = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
## A lock of hair: thin at its sides, with a ridge along the outside.
LOCK = [(-1.0, -0.1), (-0.52, 0.72), (0.0, 1.1), (0.52, 0.72), (1.0, -0.1), (0.0, -0.6)]
RIBBON = [(-1.0, 0.0), (-0.5, 1.0), (0.5, 1.0), (1.0, 0.0), (0.5, -1.0), (-0.5, -1.0)]


class Form:
    """Points, faces, what each face is made of, how light each point is painted, and how far its
    colour has turned into the second one of its stuff, from 0 to 1."""

    def __init__(self):
        self.points = np.zeros((0, 3))
        self.faces = []
        self.stuff = []
        self.shade = np.zeros(0)
        self.second = np.zeros(0)

    def add(self, points, faces, stuff, shade=1.0, second=0.0):
        """[stuff] is one name, or one for each face."""
        first = len(self.points)
        points = np.asarray(points, float).reshape(-1, 3)
        self.points = np.vstack([self.points, points])
        self.faces += [tuple(first + int(i) for i in face) for face in faces]
        self.stuff += [stuff] * len(faces) if isinstance(stuff, str) else list(stuff)
        self.shade = np.concatenate([self.shade, np.broadcast_to(np.asarray(shade, float), len(points))])
        self.second = np.concatenate([self.second, np.broadcast_to(np.asarray(second, float), len(points))])
        return self

    def merge(self, *others):
        for other in others:
            self.add(other.points, other.faces, other.stuff, other.shade, other.second)
        return self

    def moved(self, by=(0, 0, 0), scale=1.0, turn=None):
        """Scaled, then turned by a 3x3 matrix, then moved."""
        points = self.points * scale
        if turn is not None:
            points = points @ np.asarray(turn, float).T
        return Form().add(points + np.asarray(by, float), self.faces, self.stuff, self.shade, self.second)

    def mirrored(self):
        """Its other side, left for right."""
        return Form().add(self.points * (-1, 1, 1), [face[::-1] for face in self.faces], self.stuff, self.shade, self.second)

    def outward(self):
        """Turns the faces of a closed form to the outside."""
        volume = 0.0
        for face in self.faces:
            a = self.points[face[0]]
            for one, two in zip(face[1:-1], face[2:]):
                volume += np.dot(a, np.cross(self.points[one], self.points[two]))
        if volume < 0.0:
            self.faces = [face[::-1] for face in self.faces]
        return self


class Profile:
    """Values that change smoothly with height, through rows of (height, value, ...)."""

    def __init__(self, rows):
        longest = max(len(row) for row in rows)
        table = np.array(sorted(list(row) + [0.0] * (longest - len(row)) for row in rows))
        self.heights, self.values = table[:, 0], table[:, 1:]
        self.slopes = np.gradient(self.values, self.heights, axis=0)

    def __call__(self, height):
        """One array for each column of values."""
        height = np.clip(np.asarray(height, float), self.heights[0], self.heights[-1])
        low = np.clip(np.searchsorted(self.heights, height, side="right") - 1, 0, len(self.heights) - 2)
        gap = self.heights[low + 1] - self.heights[low]
        t = ((height - self.heights[low]) / gap)[..., None]
        gap = gap[..., None]
        a, b, m, n = self.values[low], self.values[low + 1], self.slopes[low], self.slopes[low + 1]
        result = (2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * gap * m + (3 * t**2 - 2 * t**3) * b + (t**3 - t**2) * gap * n
        return [result[..., i] for i in range(result.shape[-1])]


def around(degrees, width, depth=None, height=0.0, back=0.0):
    """Points on ellipses around the Y axis."""
    angle = np.radians(degrees)
    depth = width if depth is None else depth
    return np.stack(np.broadcast_arrays(np.sin(angle) * width, height, back - np.cos(angle) * depth), axis=-1)


def bump(value, middle, reach):
    """1 at the middle, falling off smoothly on both sides."""
    return np.exp(-((np.asarray(value, float) - middle) / reach) ** 2)


def curve(points, steps):
    """[steps] points along a smooth line through all of [points]."""
    points = np.asarray(points, float)
    along = np.linspace(0, len(points) - 1, len(points))
    smooth = Profile([[at, *point] for at, point in zip(along, points)])
    return np.stack(smooth(np.linspace(0, len(points) - 1, steps)), axis=-1)


def unit(vectors):
    length = np.linalg.norm(vectors, axis=-1, keepdims=True)
    return vectors / np.maximum(length, 1e-9)


def sweep(path, widths, stuff, outward, depth=1.0, section=ROUND, shade=1.0, loop=False, second=0.0):
    """A closed body along a path. Its ends are points, so give the last widths as wanted
    just before them. [outward] is a direction, or a function that gives one for a point.
    [depth] is how thick it is for its width."""
    path = np.asarray(path, float)
    count = len(path)
    widths = np.broadcast_to(np.asarray(widths, float), count)
    out = np.array([outward(p) for p in path]) if callable(outward) else np.broadcast_to(np.asarray(outward, float), path.shape)
    ahead = (np.roll(path, -1, 0) - np.roll(path, 1, 0)) if loop else np.gradient(path, axis=0)
    side = unit(np.cross(ahead, out))
    lift = unit(np.cross(side, ahead))
    n = len(section)
    first, last = (0, count) if loop else (1, count - 1)
    rings = [path[i] + side[i] * x * widths[i] + lift[i] * y * widths[i] * depth for i in range(first, last) for x, y in section]
    faces = []
    total = last - first
    for ring in range(total if loop else total - 1):
        for step in range(n):
            a, b = ring * n + step, ring * n + (step + 1) % n
            c, d = (ring + 1) % total * n + step, (ring + 1) % total * n + (step + 1) % n
            faces.append((a, b, d, c))
    points = list(rings)
    if not loop:
        points += [path[0], path[-1]]
        tip = total * n
        for step in range(n):
            faces.append((tip, (step + 1) % n, step))
            faces.append((tip + 1, (total - 1) * n + step, (total - 1) * n + (step + 1) % n))
    return Form().add(points, faces, stuff, shade, second).outward()


def ball(radius, stuff, at=(0, 0, 0), scale=(1, 1, 1), columns=10, rows=6, shade=1.0):
    up = np.linspace(-90, 90, rows + 1)
    path = np.zeros((rows + 1, 3))
    path[:, 1] = np.sin(np.radians(up)) * radius
    turn = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, columns, endpoint=False)]
    form = sweep(path, np.cos(np.radians(up)) * radius, stuff, (0, 0, 1), section=turn, shade=shade)
    form.points = form.points * scale + np.asarray(at, float)
    return form
