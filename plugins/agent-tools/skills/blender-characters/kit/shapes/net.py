"""A mesh of four-sided faces that is grown loop by loop, for bodies: every limb starts from the edge
of an opening in what it grows out of, so all of it is one surface."""
import numpy as np

from kit.shapes.form import Form


class Net:
    """Loops are lists of numbers of points, all in the same direction around."""

    def __init__(self):
        self.points, self.faces, self.tags = [], [], []

    def add(self, points):
        first = len(self.points)
        self.points += [np.asarray(point, float) for point in np.asarray(points, float).reshape(-1, 3)]
        return list(range(first, len(self.points)))

    def face(self, corners, tag):
        """[tag] is whatever its maker wants to know about it later."""
        self.faces.append(tuple(corners))
        self.tags.append(tag)

    def bridge(self, one, two, tag):
        """Faces between two loops of the same length. [tag] is a function of the step around."""
        count = len(one)
        for i in range(count):
            j = (i + 1) % count
            self.face((one[i], one[j], two[j], two[i]), tag(i))

    def cap(self, loop, tag):
        """Closes a loop of eight with three faces."""
        a, b, c, d, e, f, g, h = loop
        for corners in ((a, b, c, d), (a, d, e, h), (e, f, g, h)):
            self.face(corners, tag)

    def turned(self, loop, ring):
        """[ring] begun at the point that lies best to [loop], so that a limb does not twist."""
        here, ring = np.array([self.points[i] for i in loop]), np.asarray(ring, float)
        here, there = here - here.mean(0), ring - ring.mean(0)
        best = min(range(len(ring)), key=lambda by: np.linalg.norm(np.roll(there, -by, 0) - here, axis=1).sum())
        return best

    def neighbours(self):
        """Pairs of points that share an edge, each both ways."""
        edges = {(a, b) for face in self.faces for a, b in zip(face, face[1:] + face[:1])}
        return np.array(sorted(edges | {(b, a) for a, b in edges}))

    def spread(self, values, share, rounds):
        """Values of the points, averaged with those next to them. [share] is how much for each point."""
        values, share = np.asarray(values, float), np.asarray(share, float)[:, None]
        one, two = self.neighbours().T
        count = np.maximum(np.bincount(one, minlength=len(values)), 1)[:, None]
        for _ in range(rounds):
            near = np.zeros_like(values)
            np.add.at(near, one, values[two])
            values = values * (1 - share) + near / count * share
        return values

    def relax(self, share, rounds):
        """Evens out the surface where limbs begin."""
        self.points = list(self.spread(np.array(self.points), share, rounds))

    def form(self, stuff):
        """[stuff] gives a name for a tag, or None for what nobody sees. Also gives which points are left."""
        chosen = [stuff(tag) for tag in self.tags]
        outward = Form().add(self.points, self.faces, "any").outward().faces
        faces = [face for face, made in zip(outward, chosen) if made]
        kept = np.array(sorted({i for face in faces for i in face}), int)
        number = np.full(len(self.points), -1)
        number[kept] = np.arange(len(kept))
        return Form().add(np.array(self.points)[kept], [tuple(int(number[i]) for i in face) for face in faces], [made for made in chosen if made]), kept
