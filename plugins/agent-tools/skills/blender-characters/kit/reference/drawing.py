"""A reference picture of a figure as numbers: what belongs to it, how broad it is at each height,
and its main colours."""
import numpy as np
from PIL import Image


def load(path, box=None):
    """RGBA rows from the top. [box] is left, top, right, bottom as shares of the picture, for one
    view of a sheet with several."""
    image = Image.open(path).convert("RGBA")
    if box:
        left, top, right, bottom = box
        image = image.crop((round(left * image.width), round(top * image.height), round(right * image.width), round(bottom * image.height)))
    return np.asarray(image)


def figure(rows, tolerance=26):
    """Which pixels are the figure's: those that are not see-through, or else all that cannot be
    reached from the edges over the colour of the background."""
    solid = rows[..., 3] > 128
    if not solid.all():
        return solid
    colors = rows[..., :3].astype(int)
    edge = np.concatenate([colors[0], colors[-1], colors[:, 0], colors[:, -1]])
    plain = np.abs(colors - np.median(edge, axis=0)).max(axis=2) < tolerance
    outside = np.zeros(plain.shape, bool)
    outside[[0, -1]], outside[:, [0, -1]] = plain[[0, -1]], plain[:, [0, -1]]
    while True: # spreads along rows and columns until nothing new is found
        before = outside.sum()
        for axis in (0, 1):
            for way in (1, -1):
                outside = _spread(outside, plain, axis, way)
        if outside.sum() == before:
            return ~outside


def _spread(outside, plain, axis, way):
    """Everything plain that follows something outside without a gap."""
    if axis == 0:
        return _spread(outside.T, plain.T, 1, way).T
    outside, plain = outside[:, ::way], plain[:, ::way]
    numbers = np.arange(outside.shape[1])
    last_wall = np.maximum.accumulate(np.where(plain, -1, numbers), axis=1)
    last_seen = np.maximum.accumulate(np.where(outside, numbers, -1), axis=1)
    return (outside | plain & (last_seen > last_wall))[:, ::way]


def bounds(inside):
    """Left, top, right, bottom in pixels, the last two behind the figure."""
    rows, columns = np.flatnonzero(inside.any(axis=1)), np.flatnonzero(inside.any(axis=0))
    return columns[0], rows[0], columns[-1] + 1, rows[-1] + 1


def runs(inside, row):
    """The stretches of the figure in a row of pixels, as (from, to)."""
    line = np.concatenate([[0], inside[row].astype(int), [0]])
    ends = np.flatnonzero(np.diff(line))
    return list(zip(ends[::2], ends[1::2]))


def colors(rows, inside, count=8):
    """The main colours and what share of the figure each has. Outlines and mixtures at edges are
    not counted, as they lie in no even area."""
    image = rows[..., :3].astype(int)
    even = inside.copy()
    for axis in (0, 1):
        for way in (1, -1):
            even &= np.abs(image - np.roll(image, way, axis)).max(axis=2) < 14
    chosen = image[even] if even.sum() > 50 else image[inside]
    strip = Image.fromarray(chosen[None].astype(np.uint8), "RGB").quantize(count, method=Image.Quantize.MAXCOVERAGE)
    palette = np.array(strip.getpalette()[:count * 3]).reshape(-1, 3)
    places = np.asarray(strip)[0]
    found = [(int((places == index).sum()), palette[index]) for index in range(len(palette))]
    return [("%02x%02x%02x" % tuple(color), share / len(chosen)) for share, color in sorted(found, key=lambda each: -each[0]) if share]
