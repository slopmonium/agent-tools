"""Plates and cloth: a flat pattern, cut out first and then wrapped around a surface."""
import bmesh
import numpy as np

from kit.shapes.form import Form, unit


def lines(start, end, count, *extra):
    """Evenly spaced cutting lines, and some more where a border needs them."""
    even = np.linspace(start, end, count)
    reach = abs(end - start) / (count - 1) * 0.35
    kept = [at for at in even if at in (start, end) or all(abs(at - other) > reach for other in extra)]
    return np.array(sorted({float(at) for at in kept + list(extra)}))


def inside(polygon, at):
    result = False
    for (ax, ay), (bx, by) in zip(polygon, np.roll(polygon, 1, axis=0)):
        if (ay > at[1]) != (by > at[1]) and at[0] < (bx - ax) * (at[1] - ay) / (by - ay) + ax:
            result = not result
    return result


class Pattern:
    """A flat piece between lines across (u) and along (v)."""

    def __init__(self, us, vs, stuff):
        """[stuff] is a name, or a function that gives one for a place on the pattern."""
        self.mesh = bmesh.new()
        grid = [[self.mesh.verts.new((u, v, 0)) for u in us] for v in vs]
        for low, high in zip(grid, grid[1:]):
            for i in range(len(us) - 1):
                self.mesh.faces.new((low[i], low[i + 1], high[i + 1], high[i]))
        self.stuff = stuff if callable(stuff) else lambda u, v: stuff
        self.marks = []

    def mark(self, polygon, stuff):
        """Cuts a shape into it that is made of something else."""
        polygon = np.asarray(polygon, float)
        low, high = polygon.min(0), polygon.max(0)
        for one, two in zip(polygon, np.roll(polygon, -1, axis=0)):
            near = [f for f in self.mesh.faces if all(
                max(v.co[i] for v in f.verts) > low[i] and min(v.co[i] for v in f.verts) < high[i] for i in (0, 1))]
            # Only what the edge itself runs through.
            start, end = np.minimum(one, two) - 1e-6, np.maximum(one, two) + 1e-6
            near = [f for f in near if all(
                max(v.co[i] for v in f.verts) >= start[i] and min(v.co[i] for v in f.verts) <= end[i] for i in (0, 1))]
            along = two - one
            parts = list({p for f in near for p in (f, *f.edges, *f.verts)})
            bmesh.ops.bisect_plane(self.mesh, geom=parts, plane_co=(*one, 0), plane_no=(along[1], -along[0], 0), dist=1e-7)
        self.marks.append((polygon, stuff))
        return self

    def cut(self):
        """Points on the pattern, faces, and what each is made of."""
        bmesh.ops.triangulate(self.mesh, faces=[f for f in self.mesh.faces if len(f.verts) > 4])
        self.mesh.verts.index_update()
        points = np.array([v.co[:2] for v in self.mesh.verts])
        faces = [tuple(v.index for v in f.verts) for f in self.mesh.faces]
        kinds = []
        for face in faces:
            middle = points[list(face)].mean(0)
            kinds.append(next((stuff for polygon, stuff in self.marks if inside(polygon, middle)), None) or self.stuff(*middle))
        self.mesh.free()
        return points, faces, kinds


def wrap(pattern, surface, thick=0.0, lining=None, lift=None, shade=1.0, back=True):
    """Lays a pattern on surface(u, v). With [thick], it gets edges and a back made of [lining],
    or of the same stuff. Leave out a [back] that is never seen. [lift](u, v) raises places
    off the surface. [shade] is a number, one for each point, or a function of (u, v)."""
    flat, faces, kinds = pattern.cut()
    u, v = flat[:, 0], flat[:, 1]
    points = surface(u, v)
    step_u, step_v = np.ptp(u) * 1e-4, np.ptp(v) * 1e-4
    normals = unit(np.cross(surface(u + step_u, v) - surface(u - step_u, v), surface(u, v + step_v) - surface(u, v - step_v)))
    # The outside is where the surface bulges to.
    if np.mean(np.sum(normals * (points - points.mean(0)), axis=1)) < 0.0:
        normals = -normals
    if lift is not None:
        points = points + normals * np.asarray(lift(u, v), float)[:, None]
    face = faces[len(faces) // 2]
    if np.dot(np.cross(points[face[1]] - points[face[0]], points[face[2]] - points[face[0]]), normals[face[0]]) < 0.0:
        faces = [f[::-1] for f in faces]
    if callable(shade):
        shades = np.broadcast_to(np.asarray(shade(u, v), float), len(points))
    elif np.ndim(shade) == 0:
        shades = np.full(len(points), float(shade))
    else:
        shades = shade
    form = Form().add(points, faces, kinds, shades)
    if thick <= 0.0:
        return form
    n = len(points)
    if back:
        form.add(points - normals * thick, [f[::-1] for f in faces], kinds if lining is None else lining, shades)
    rims = {}
    for f, kind in zip(faces, kinds):
        for a, b in zip(f, f[1:] + f[:1]):
            rims[(a, b)] = kind
    edges = [(edge, kind) for edge, kind in rims.items() if edge[::-1] not in rims]
    if not back: # only the edge itself is turned inward
        border = sorted({point for edge, _ in edges for point in edge})
        inner = dict(zip(border, range(n, n + len(border))))
        form.add(points[border] - normals[border] * thick, [], [], shades[border])
    else:
        inner = {point: point + n for edge, _ in edges for point in edge}
    form.faces += [(b, a, inner[a], inner[b]) for (a, b), _ in edges]
    form.stuff += [kind for _, kind in edges]
    return form
