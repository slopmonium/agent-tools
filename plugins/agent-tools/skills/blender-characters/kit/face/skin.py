"""The skin of the head: loops around eye, nose and mouth, an even net between them, and real
openings with walls that lead inward. One half is laid out flat and mirrored."""
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from kit.shapes.patch import inside
from kit.face import lines, paint
from kit.face.expression import CALM
from kit.face.part import Part, smooth, turned
from kit.face.surface import angle_at, on_head, soft_normals
from kit.face.untangle import Untangler

## Loops around the eye as a share of its size, and how far they go along with the lid.
EYE_LOOPS = [(0.0, 1.0), (0.055, 0.96), (0.13, 0.84), (0.23, 0.62), (0.36, 0.32), (0.52, 0.08)]
## Loops around the mouth in metres, and how far they go along with the lips.
LIP_LOOPS = [(0.0, 1.0), (0.0008, 0.99), (0.0017, 0.97), (0.0028, 0.92), (0.0042, 0.84), (0.0064, 0.66)]
NOSE_LOOPS = [(0.0015, 0.0014), (0.0030, 0.0031), (0.0048, 0.0053), (0.0074, 0.0086)]
NOSE = np.array([0.0, 0.0520])
FLAT = 0.0014 ## metres for a degree, so that the flat layout is about as wide as the head
SIDE, TOP = 118.0, 0.2
NET = 0.0066
JAW = 0.0052 ## how far the chin drops when the mouth is wide open


class Skin:
    """The same points for every expression."""

    def __init__(self, look, shades):
        self._look, self._shades = look, shades
        self._eye, self._lip = _eye_loop(look, CALM), _lip_loop(look, CALM)
        self._layout, self._faces = self._laid_out()
        eyes, lips = len(EYE_LOOPS) * len(self._eye), len(LIP_LOOPS) * len(self._lip)
        held = np.abs(self._layout[:, 0]) < 1e-6 # the middle line, the lids and the lips
        held[:len(self._eye)] = held[eyes:eyes + len(self._lip)] = held[eyes + lips:] = True
        self._net = Untangler(self._layout, self._faces, held)

    def shaped(self, face=CALM):
        look, shades = self._look, self._shades
        half = Part(self._points(face), self._faces, shades.on_skin(look, self._layout), ink=1.0)
        parts = [half, _eye_wall(look, shades, face), _lip_wall(look, face), _nape(shades), _under(shades, half.points[self._layout[:, 1] < 1e-6])]
        return [side for part in parts for side in (part, part.mirrored())]

    def _points(self, face):
        """The layout, moved along by lids and lips."""
        eye, lip = _eye_loop(self._look, face) - self._eye, _lip_loop(self._look, face) - self._lip
        places, first = self._layout.copy(), 0
        for _size, share in EYE_LOOPS:
            places[first:first + len(eye)] += eye * share
            first += len(eye)
        for _size, share in LIP_LOOPS:
            places[first:first + len(lip)] += lip * share
            first += len(lip)
        places = self._net.smoothed(places)
        degrees = np.where(np.arange(len(places)) < first, angle_at(places[:, 0], places[:, 1]), self._degrees)
        points = on_head(degrees, places[:, 1])
        drop = face.open / 0.0075 * JAW * smooth(0.034, 0.012, self._layout[:, 1]) * smooth(95, 45, self._degrees)
        points[first:, 1] -= drop[first:]
        fuller = face.corners / 0.003 * 0.0011 # cheeks rise with a smile
        points[:, 2] -= fuller * np.exp(-((places[:, 0] - 0.036) / 0.014) ** 2 - ((places[:, 1] - 0.052) / 0.012) ** 2)
        return points

    def _laid_out(self):
        """Places seen from the front, and faces between them."""
        middle = self._look.middle
        loops = [middle + (self._eye - middle) * (1 + size) for size, _share in EYE_LOOPS]
        turn = np.linspace(0, np.pi, len(self._lip))
        way = np.stack([np.sin(turn), np.cos(turn)], 1)
        loops += [self._lip + way * size for size, _share in LIP_LOOPS]
        turn = np.linspace(0, np.pi, 9)
        loops += [NOSE + np.stack([np.sin(turn) * wide, np.cos(turn) * tall], 1) for wide, tall in NOSE_LOOPS]
        flat = [_flat(loop) for loop in loops]
        closed = [True] * len(EYE_LOOPS) + [False] * (len(LIP_LOOPS) + len(NOSE_LOOPS))
        outer = [flat[len(EYE_LOOPS) - 1], flat[len(EYE_LOOPS) + len(LIP_LOOPS) - 1], flat[-1]]
        edges, first = [], 0
        for loop, whole in zip(flat, closed):
            count = len(loop)
            edges += [(first + i, first + (i + 1) % count) for i in range(count if whole else count - 1)]
            first += count
        border = _border([loop for loop, whole in zip(flat, closed) if not whole])
        net = _net(outer)
        places = np.concatenate([*flat, [_flat(NOSE[None])[0]], border, net])
        found = delaunay_2d_cdt([Vector(place) for place in places], edges, [], 0, 1e-7)
        assert len(found[0]) == len(places), "Two places of the layout are the same."
        holes = [flat[0], np.concatenate([flat[len(EYE_LOOPS)], [[-0.001, lines.MOUTH[1]]]])]
        middles = places[np.array(found[2])].mean(1)
        faces = [_outward(places, face) for face, middle in zip(found[2], middles) if middle[0] > 1e-6 and not any(inside(hole, middle) for hole in holes)]
        self._degrees = places[:, 0] / FLAT
        seen = np.stack([on_head(self._degrees, places[:, 1])[:, 0], places[:, 1]], 1)
        return seen, faces


def _eye_loop(look, face):
    upper, lower = lines.lids(look, face)
    return np.concatenate([upper, lower[-2:0:-1]])


def _lip_loop(look, face):
    """From the middle of the upper lip around the corner to the middle of the lower one."""
    lips = lines.lips(look, face)
    return np.concatenate([lips.upper, lips.lower[-2::-1]])


def _flat(places):
    return np.stack([angle_at(places[:, 0], places[:, 1]) * FLAT, places[:, 1]], 1)


def _border(loops):
    """The middle line where no loop crosses it, and the outer edges."""
    taken = [(loop[:, 1].min(), loop[:, 1].max()) for loop in loops]
    rows = np.concatenate([[0, 0.0012, 0.0036, 0.0080, 0.0130, 0.0180], np.arange(0.0665, TOP - 0.004, NET), [TOP]])
    middle = [(0.0, y) for y in rows if not any(low - 0.002 < y < high + 0.002 for low, high in taken)]
    side = [(SIDE * FLAT, y) for y in side_rows()]
    ends = [(x, y) for y in (0.0, TOP) for x in np.arange(12, SIDE - 6, 13.0) * FLAT]
    return np.array(middle + side + ends)


def side_rows():
    return np.concatenate([[0, 0.0012, 0.006, 0.014, 0.024, 0.036], np.linspace(0.05, TOP, 9)])


def _net(loops):
    """Staggered rows that keep away from the loops. Coarser where hair covers it."""
    result, row, y = [], 0, 0.0012
    while y < TOP - 0.004:
        step = NET * (0.58 if y < 0.020 else 1.0 if y < 0.115 else 1.9)
        for x in np.arange(step * (0.5 if row % 2 else 1.0), SIDE * FLAT - step * 0.5, step):
            if x > 0.150:
                if (len(result) + row) % 2:
                    continue
            place = np.array([x, y])
            near = min(np.linalg.norm(loop - place, axis=1).min() for loop in loops)
            if near > step * 0.55 and not any(inside(np.concatenate([loop, [[-0.001, loop[-1, 1]], [-0.001, loop[0, 1]]]]) if abs(loop[0, 0]) < 1e-6 else loop, place) for loop in loops):
                result.append(place)
        y += step * 0.9
        row += 1
    return np.array(result)


def _outward(places, face):
    """Her right side seen from the front has x to the left, so faces turn clockwise here."""
    a, b, c = (places[i] for i in face)
    turned = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return tuple(face) if turned < 0 else tuple(face[::-1])


def _eye_wall(look, shades, face):
    """From the lids inward. Dark under the upper lid, as its lashes are, and wet red at the lower."""
    loop = _eye_loop(look, face)
    edge = on_head(angle_at(*loop.T), loop[:, 1])
    out = look.middle + (loop - look.middle) * 1.03
    inner = on_head(angle_at(*out.T), out[:, 1]) + (0, 0, 0.0052)
    count = len(loop)
    upper = np.arange(count) < lines.UPPER_COUNT
    color = np.where(upper[:, None], shades.ink, shades.waterline)
    faces = [(i, count + i, count + (i + 1) % count, (i + 1) % count) for i in range(count)]
    points = np.concatenate([edge, inner])
    middle = np.array([*look.middle, 0]) * (1, 1, 0)
    return Part(points, turned(points, faces, (middle - points) * (1, 1, 0)), np.concatenate([color, color * 0.9]), soft_normals(np.concatenate([edge, edge])))


def _lip_wall(look, face):
    """The slit between the lips, and the mouth behind it."""
    loop = _lip_loop(look, face)
    edge = on_head(angle_at(*loop.T), loop[:, 1])
    rows, paints = [edge], [paint.LIP_LINE]
    middle = np.array([0.0, lines.MOUTH[1] - face.open * 0.3])
    for deep, size, color in ((0.0016, 1.0, paint.LIP_LINE), (0.0070, 1.12, paint.MOUTH), (0.0150, 0.8, paint.MOUTH_DEEP)):
        ring = middle + (loop - middle) * size
        row = np.column_stack([ring, edge[:, 2] + deep])
        rows.append(row)
        paints.append(color)
    back = np.array([[0.0, middle[1], edge[:, 2].max() + 0.018]])
    count = len(loop)
    faces = [(r * count + i, r * count + i + 1, (r + 1) * count + i + 1, (r + 1) * count + i) for r in range(3) for i in range(count - 1)]
    faces += [(3 * count + i, 3 * count + i + 1, 4 * count) for i in range(count - 1)]
    points = np.concatenate([*rows, back])
    color = np.concatenate([np.tile(each, (count, 1)) for each in paints] + [[paint.MOUTH_DEEP]])
    return Part(points, turned(points, faces, np.array([0, middle[1], back[0, 2] - 0.010]) - points), color, soft_normals(np.concatenate([edge] * 4 + [edge[:1]])))


def _nape(shades):
    """Closes the head behind the ears, down to under the chin."""
    rows, columns = side_rows()[:11], np.array([SIDE, 140, 160, 180])
    across, up = np.meshgrid(columns, rows)
    points = on_head(across.ravel(), up.ravel())
    wide = len(columns)
    faces = [(r * wide + i, (r + 1) * wide + i, (r + 1) * wide + i + 1, r * wide + i + 1) for r in range(len(rows) - 1) for i in range(wide - 1)]
    return Part(points, turned(points, faces, points - (0, 0.05, 0)), np.tile(shades.skin, (len(points), 1)), ink=1.0)


def _under(shades, rim):
    """Closes the small gap under the chin."""
    rim = rim[np.argsort(rim[:, 2])]
    middle = np.array([[0.0, rim[:, 1].mean(), rim[:, 2].mean()]])
    ring = np.concatenate([rim, on_head(np.array([140.0, 160.0, 180.0]), np.zeros(3)), middle])
    last = len(ring) - 1
    faces = [(i, i + 1, last) for i in range(last - 1)]
    return Part(ring, turned(ring, faces, np.tile((0.0, -1.0, 0.0), (len(ring), 1))), np.tile(shades.skin, (len(ring), 1)), ink=1.0)
