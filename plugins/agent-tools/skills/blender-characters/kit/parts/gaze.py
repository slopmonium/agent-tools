"""Draws eyes, brows and mouth as a picture that lies on the front of the head.

The picture is a square of 1024 units, x to the right and y down. Its lower edge is the chin.
Eyes are drawn outward from the middle, so that both come from the same numbers."""
from dataclasses import dataclass, field

import numpy as np

UNITS, FINE = 1024, 3 ## the picture's own measure, and how many times finer it is drawn than it ends up
EYE_X, EYE_Y, MOUTH_Y = 216, 524, 838


@dataclass(frozen=True)
class Gaze:
    ## How much higher the outer corner is than the inner, negative being up.
    slant: float
    ## Height and width of the open eye, and how flat the upper lid lies on it, from 0 to 1.
    tall: float
    wide: float
    flat: float
    iris: float
    ## The brow's height at its inner and outer end, how far it arches, and its thickness along.
    brow: tuple
    ## line, smirk, smile or grin
    mouth: str


GAZES = {
    "calm": Gaze(-10, 168, 216, 0.35, 88, (-196, -226, -26, (20, 26, 6)), "line"),
    "sharp": Gaze(-34, 146, 226, 0.55, 78, (-150, -236, -10, (34, 34, 6)), "smirk"),
    "gentle": Gaze(14, 160, 212, 0.30, 90, (-236, -206, -44, (16, 24, 8)), "smile"),
    "bright": Gaze(-6, 206, 212, 0.05, 98, (-246, -250, -46, (18, 24, 8)), "grin"),
    "cool": Gaze(-18, 134, 224, 0.62, 84, (-206, -222, -14, (14, 20, 5)), "line"),
}


@dataclass(frozen=True)
class Face:
    """Colours are sRGB. [ink] is for lashes and brows: a dark tone of the hair looks softer than black."""
    eyes: tuple
    ink: tuple
    gaze: Gaze = field(default_factory=lambda: GAZES["calm"])
    closed: bool = False


def draw(face, skin, size=512):
    """Rows of colours from the top down, sRGB from 0 to 1."""
    board = _Board(size, skin)
    for side in (-1, 1):
        _eye(board, face, side)
    dark = tuple(0.55 * a + 0.45 * b for a, b in zip(skin, face.ink))
    board.fill([(505, 724), (521, 718), (517, 732)], dark, 0.55)
    _mouth(board, face, skin, dark)
    return board.done()


def _eye(board, face, side):
    gaze, w, h, slant = face.gaze, face.gaze.wide, face.gaze.tall, face.gaze.slant

    def at(x, y):
        return UNITS / 2 + side * (EYE_X + x), EYE_Y + y
    inner, outer = at(-w / 2, 10), at(w / 2, slant)
    if face.closed:
        board.stroke(curve([inner, at(-w * 0.2, h * 0.42 + 8), at(w * 0.25, h * 0.40 + slant), outer]), (10, 26, 30, 16), face.ink)
        board.stroke(curve([outer, at(w / 2 + 22, slant - 2), at(w / 2 + 40, slant - 14)]), (18, 8, 2), face.ink)
    else:
        top = curve([inner, at(-w * 0.42, -h * 0.72), at(w * 0.05, -h * (0.80 - 0.25 * gaze.flat)), at(w * 0.40, -h * 0.55 + slant * 0.6), outer])
        low = curve([outer, at(w * 0.34, h * 0.46 + slant * 0.3), at(-w * 0.18, h * 0.62), inner])
        eye = board.inside(np.concatenate([top, low]))
        board.paint(eye, (0.97, 0.96, 0.97))
        # The lid throws a shadow on the white, and the iris is darkest under it.
        board.paint(eye * board.above(EYE_Y - h * 0.10, h * 0.22), tuple(0.72 * c + 0.10 for c in face.ink), 0.35)
        middle, r = at(-8, -4 + h * 0.02), gaze.iris
        iris = eye * board.round(middle, r * 0.86, r * 1.08)
        board.paint(iris, face.eyes)
        board.paint(iris * board.above(middle[1] - r * 0.1, r * 0.9), tuple(c * 0.35 for c in face.eyes), 0.75)
        board.paint(iris * board.round((middle[0], middle[1] + r * 0.62), r * 0.52, r * 0.34), tuple(c + (1 - c) * 0.55 for c in face.eyes), 0.7)
        board.paint(iris * (1 - board.round(middle, r * 0.86 - 13, r * 1.08 - 13)), tuple(c * 0.30 for c in face.eyes), 0.8)
        board.paint(eye * board.round(middle, r * 0.34, r * 0.46), tuple(c * 0.16 for c in face.eyes), 0.95)
        board.paint(eye * board.round((middle[0] - r * 0.34, middle[1] - r * 0.43), r * 0.27, r * 0.29), (1, 1, 1))
        board.paint(eye * board.round((middle[0] + r * 0.38, middle[1] + r * 0.52), r * 0.14, r * 0.14), (1, 1, 1), 0.8)
        board.stroke(top + (0, -6), (12, 34, 38, 34, 26), face.ink)
        board.stroke(curve([outer, at(w / 2 + 18, slant - 12), at(w / 2 + 48, slant - 44)]), (32, 18, 2), face.ink)
        board.stroke(curve([at(w * 0.34, -h * 0.40 + slant * 0.8), at(w * 0.5, -h * 0.52 + slant), at(w * 0.62, -h * 0.62 + slant)]), (20, 10, 2), face.ink)
        board.stroke(low[4:26], (12, 9, 2), face.ink, 0.8)
        board.stroke(curve([at(-w * 0.30, -h * 0.80), at(w * 0.05, -h), at(w * 0.42, -h * 0.74 + slant * 0.6)]), (2, 9, 3), face.ink, 0.5)
    inside, outside, arch, widths = gaze.brow
    board.stroke(curve([at(-w * 0.50, inside), at(-w * 0.05, (inside + outside) / 2 + arch), at(w * 0.56, outside + 8)]), widths, face.ink)


def _mouth(board, face, skin, dark):
    x, y = UNITS / 2, MOUTH_Y
    match face.gaze.mouth:
        case "line":
            board.stroke(curve([(x - 46, y), (x, y + 7), (x + 46, y)]), (4, 11, 11, 4), dark)
        case "smirk":
            board.stroke(curve([(x - 54, y + 4), (x + 10, y + 14), (x + 66, y - 20)]), (4, 12, 14, 5), dark)
        case "smile":
            board.stroke(curve([(x - 58, y - 10), (x, y + 22), (x + 58, y - 10)]), (4, 11, 11, 4), dark)
        case "grin":
            board.fill(np.concatenate([curve([(x - 54, y - 14), (x, y - 2), (x + 54, y - 14)]), curve([(x + 54, y - 14), (x, y + 62), (x - 54, y - 14)])]), (0.55, 0.22, 0.22))
            board.fill([(x - 38, y - 9), (x, y - 4), (x + 38, y - 9), (x + 30, y + 4), (x - 30, y + 4)], (1, 1, 1))
        case other:
            raise ValueError(f"No mouth is called {other}")
    board.stroke(curve([(x - 20, y + 42), (x, y + 47), (x + 20, y + 42)]), (2, 7, 2), dark, 0.35)


def curve(points, count=48):
    """A smooth line pulled toward its middle points."""
    layers = np.repeat(np.asarray(points, float)[None], count, axis=0)
    share = np.linspace(0, 1, count)[:, None, None]
    while layers.shape[1] > 1:
        layers = layers[:, :-1] * (1 - share) + layers[:, 1:] * share
    return layers[:, 0]


class _Board:
    def __init__(self, size, ground):
        self.count = size * FINE
        self.colors = np.ones((self.count, self.count, 3)) * ground
        steps = (np.arange(self.count) + 0.5) * UNITS / self.count
        self.x, self.y = steps[None, :], steps[:, None]

    def inside(self, polygon):
        polygon, result = np.asarray(polygon, float), np.zeros((self.count, self.count), bool)
        scale = self.count / UNITS
        low, high = np.floor(polygon.min(0) * scale).astype(int), np.ceil(polygon.max(0) * scale).astype(int) + 1
        rows, columns = slice(max(low[1], 0), high[1]), slice(max(low[0], 0), high[0])
        x, y = self.x[:, columns], self.y[rows]
        part = np.zeros((y.shape[0], x.shape[1]), bool)
        for (ax, ay), (bx, by) in zip(polygon, np.roll(polygon, 1, axis=0)):
            if ay != by:
                part ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
        result[rows, columns] = part
        return result.astype(float)

    def round(self, middle, width, height):
        return (((self.x - middle[0]) / width) ** 2 + ((self.y - middle[1]) / height) ** 2 < 1).astype(float)

    def above(self, height, soft):
        """1 above a height, fading to 0 below it."""
        return np.clip(0.5 - (self.y - height) / (2 * soft), 0, 1)

    def paint(self, where, color, strength=1.0):
        share = (where * strength)[..., None]
        self.colors = self.colors * (1 - share) + np.asarray(color) * share

    def fill(self, polygon, color, strength=1.0):
        self.paint(self.inside(polygon), color, strength)

    def stroke(self, path, widths, color, strength=1.0):
        """A line of changing thickness."""
        share = np.linspace(0, 1, len(path))
        half = np.interp(share, np.linspace(0, 1, len(widths)), widths)[:, None] / 2
        along = np.gradient(path, axis=0)
        aside = np.stack([-along[:, 1], along[:, 0]], axis=1)
        aside /= np.linalg.norm(aside, axis=1, keepdims=True) + 1e-6
        # Piece by piece, or a tight curve would cut holes where the line lies over itself.
        where = np.zeros((self.count, self.count))
        left, right = path + aside * half, path - aside * half
        for i in range(len(path) - 1):
            where = np.maximum(where, self.inside([left[i], left[i + 1], right[i + 1], right[i]]))
        self.paint(where, color, strength)

    def done(self):
        size = self.count // FINE
        return self.colors.reshape(size, FINE, size, FINE, 3).mean(axis=(1, 3))
