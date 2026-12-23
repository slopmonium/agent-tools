"""An ear: a dished leaf with a rolled rim, and its back."""
import numpy as np

from kit.shapes.form import unit
from kit.face import lines
from kit.face.part import Part, mix, smooth, turned
from kit.face.surface import soft_normals

ROOT = np.array([0.0815, 0.0905, 0.0100]) ## the middle, on her right side
TALL = 0.027
## From the front of the lobe up around the rim, in shares of its height: back from the root and up.
OUTLINE = [(-0.16, -0.92), (0.10, -1.02), (0.36, -0.78), (0.60, -0.28), (0.80, 0.24), (0.78, 0.72), (0.48, 1.04), (0.06, 1.02), (-0.20, 0.72), (-0.26, 0.20), (-0.24, -0.40)]
## From the middle to the rim and over it: share of the outline, how far out, and how dark.
ROWS = [(0.0, -0.10, 0.85), (0.30, -0.08, 0.75), (0.48, 0.09, 0.15), (0.64, 0.10, 0.10), (0.76, 0.03, 0.60), (0.88, 0.16, 0.0), (0.97, 0.17, 0.0), (1.02, 0.08, 0.0), (0.92, -0.10, 0.3), (0.55, -0.24, 0.6)]
COUNT = 26


def ear(shades):
    loop = lines.evenly([*OUTLINE, OUTLINE[0]], COUNT + 1)[:-1] * TALL
    middle = np.array([0.16, 0.05]) * TALL
    out = unit(np.array([1.0, 0.05, -0.52]))
    back = unit(np.cross(out, (0, 1, 0)))
    back = back if back[2] > 0 else -back
    up = np.cross(back, out)
    up = up if up[1] > 0 else -up
    up = unit(up + back * 0.16)
    points, paints = [], []
    for share, lift, dark in ROWS:
        flat = middle + (loop - middle) * share
        # The rim fades into the cheek at the front, where the ear has none.
        rim = smooth(-0.30, 0.10, flat[:, 0] / TALL)
        height = lift * TALL * rim + (1 - rim) * 0.02 * TALL * (lift > 0)
        points.append(ROOT + flat[:, :1] * back + flat[:, 1:] * up + height[:, None] * out + (flat[:, :1] / TALL) ** 2 * out * 0.004)
        paints.append(mix(shades.skin, shades.warm, np.full(COUNT, dark * 0.7) * np.maximum(rim, 0.4)))
    points = np.concatenate(points)
    faces = [(r * COUNT + i, r * COUNT + (i + 1) % COUNT, (r + 1) * COUNT + (i + 1) % COUNT, (r + 1) * COUNT + i) for r in range(len(ROWS) - 1) for i in range(COUNT)]
    front = 6 * COUNT # faces of the dish look out, those behind the rim look back
    way = np.tile(out, (len(points), 1))
    behind = np.tile(-out, (len(points), 1))
    faces = [*turned(points, faces[:front], way), *turned(points, faces[front:front + COUNT], points - ROOT), *turned(points, faces[front + COUNT:], behind)]
    return Part(points, faces, np.concatenate(paints), unit(soft_normals(points) * 0.7 + out * 0.3), ink=np.repeat([0.0] * 5 + [1.0] * (len(ROWS) - 5), COUNT))
