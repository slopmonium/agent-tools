"""Hair in locks over a combed scalp. In chin coordinates, like the head."""
import numpy as np

from kit.shapes.form import LOCK, RIBBON, Form, ball, curve, sweep, unit
from kit.shapes.patch import Pattern, wrap

MIDDLE = np.array([0.0, 0.118, 0.006])
ROUND = np.array([0.0965, 0.124, 0.110])


def on_head(degrees, height, out=0.0):
    """A place on the hair, by degrees around from the front and height above the chin.
    Below the ears it hangs straight down."""
    up = np.clip((height - MIDDLE[1]) / ROUND[1], -1, 1)
    level = np.sqrt(max(1 - up * up, 0)) if up > 0 else 1.0
    angle = np.radians(degrees)
    return np.array([np.sin(angle) * (ROUND[0] * level + out), height + out * max(up, 0) * 0.5, MIDDLE[2] - np.cos(angle) * (ROUND[2] * level + out)])


def away(point):
    """Away from the middle of the head, for the flat side of a lock."""
    return unit((point - MIDDLE) * (1, 0.8, 1))


def as_one(points):
    """Directions of the whole head of hair at some places, as if it had no locks. What hangs
    below hardly looks down."""
    way = (points - MIDDLE) / ROUND**2
    way[way[:, 1] < 0, 1] *= 0.35
    return unit(way)


def lock(places, width, stuff="hair", depth=0.42, steps=8, shade=1.0, start=0.55, full=0.35, sharp=0.75, tips=None):
    """One lock through places on the head: degrees, height, distance. It is widest [full] of
    the way along. [tips] is where along it the colour begins to turn into the second one of its
    stuff, and where it has."""
    return tuft([on_head(*place) for place in places], width, away, stuff, depth, steps, shade, start, full, sharp, tips)


def tuft(path, width, outward, stuff="hair", depth=0.42, steps=8, shade=1.0, start=0.55, full=0.35, sharp=0.75, tips=None):
    """A lock through any points, such as in a tail that stands off the head."""
    path = curve(path, steps)
    along = np.linspace(0, 1, steps)
    taper = np.where(along < full, start + (1 - start) * np.sin(along / full * np.pi / 2), np.maximum(1 - ((along - full) / (1 - full)) ** 1.7, 0) ** sharp)
    # Darker where it grows and lighter toward the tip.
    shades = np.repeat(shade * np.interp(along[1:-1], [0, 0.5, 1], [0.90, 1.0, 1.06]), len(LOCK))
    turned = np.zeros(steps) if tips is None else np.clip((along - tips[0]) / (tips[1] - tips[0]), 0, 1)
    second = np.concatenate([np.repeat(turned[1:-1], len(LOCK)), turned[[0, -1]]])
    return sweep(path, width * taper, stuff, outward, depth, LOCK, np.concatenate([shades, [shade * 0.9, shade * 1.06]]), second=second)


def scalp(hairline, knot, reach=0.92, columns=72, rows=9):
    """Hair combed from the hairline, given as (degrees, height), to a knot, in clear ridges."""
    ridge = lambda degrees: np.where(np.rint(degrees / 360 * columns).astype(int) % 2 == 0, 1.0, 0.0)
    risen = lambda along: np.sqrt(np.sin(np.pi * np.clip(along, 0.02, 1)))
    form, _ = _combed(hairline, knot, reach, columns, rows, lambda degrees, along: 0.0035 * ridge(degrees) * risen(along))
    # The grooves between the strands are darker.
    form.shade = np.tile(np.where(np.arange(columns + 1) % 2 == 0, 1.0, 0.80), rows)
    return form


def drawn_back(hairline, knot, relief=0.0024, groove=0.17, volume=0.007, reach=0.92, columns=180, rows=13):
    """Hair combed smoothly to a knot. Its strands are shallow, uneven waves in one surface, so
    no ink lines appear between them as they do between locks. [relief] is how high the waves
    are and [volume] how far the hair stands off the head, [groove] how much darker it is
    between them. [folds] tells whether a hairline suits it."""
    risen = lambda along: np.sqrt(np.sin(np.pi * np.clip(along, 0.0, 0.97)))
    form, us = _combed(hairline, knot, reach, columns, rows, lambda degrees, along: risen(along) * (volume + relief * _waves(degrees)))
    form.shade = np.tile(1.0 - groove * (0.5 - 0.5 * _waves(us)), rows)
    return form


def folds(hairline, knot):
    """Degrees at which hair combed from this hairline to the knot would lie over itself, which
    shows as a dark crease. It happens where the hairline runs toward the knot, as in front of
    the ears if it reaches far down there."""
    degrees = np.linspace(0, 180, 181)
    toward, roots = _toward(knot), _roots(hairline, degrees)
    across = unit(np.cross((1, 0, 0), toward))
    flat = roots - (roots @ toward)[:, None] * toward
    turned = np.unwrap(np.arctan2(flat @ np.cross(toward, across), flat @ across))
    steps = np.diff(turned) * np.sign(turned[-1] - turned[0])
    return degrees[:-1][steps <= 0]


def _waves(degrees):
    """Uneven strands around the head, from -1 to 1."""
    return sum(np.sin(np.radians(degrees) * often + start) * high for often, start, high in ((17, 0.4, 0.40), (29, 1.9, 0.35), (47, 4.1, 0.25)))


def _toward(knot):
    return unit((np.asarray(knot, float) - MIDDLE) / ROUND)


def _roots(hairline, degrees):
    """Where the hair begins, as directions from the middle of a head that is made round."""
    around, heights = np.array(hairline).T
    turned = np.abs((degrees + 180) % 360 - 180)
    up = np.clip((np.interp(turned, around, heights) - MIDDLE[1]) / ROUND[1], -1, 1)
    level, angle = np.sqrt(1 - up * up), np.radians(degrees)
    return np.stack([np.sin(angle) * level, up, -np.cos(angle) * level], axis=-1)


def _combed(hairline, knot, reach, columns, rows, lift):
    """A surface from the hairline to the knot, and the degrees of its columns. [lift] is how
    far it stands off the head."""
    toward = _toward(knot)

    def surface(degrees, along):
        root = _roots(hairline, degrees)
        gap = np.arccos(np.clip(root @ toward, -1, 1))[:, None]
        t = along[:, None]
        at = (np.sin((1 - t) * gap) * root + np.sin(t * gap) * toward) / np.sin(gap)
        return MIDDLE + at * (ROUND + 0.002 + lift(degrees, along)[:, None])
    us = np.linspace(-180, 180, columns + 1)
    return wrap(Pattern(us, np.linspace(0, reach, rows), "hair"), surface), us


def short(hairline, whorl=(0.012, 0.232, 0.030)):
    """The base of short hair: combed from the crown of the head to the hairline."""
    return scalp(hairline, whorl, reach=0.97)


def braided_knot(at, facing, around=0.031, thick=0.016, strand=0.0145, turns=5):
    """A braid coiled into a bun."""
    facing = unit(np.asarray(facing, float))
    side = unit(np.cross((0, 1, 0), facing))
    up = np.cross(facing, side)
    form = Form()
    steps = 33
    for index in range(3):
        angle = np.linspace(0, 2 * np.pi, steps, endpoint=False)
        twist = angle * turns + 2 * np.pi * index / 3
        ring = np.cos(angle)[:, None] * side + np.sin(angle)[:, None] * up
        path = np.asarray(at) + ring * (around + np.cos(twist) * thick * 0.62)[:, None] + facing * (np.sin(twist) * thick)[:, None]
        form.merge(sweep(path, strand, "hair", facing, 0.8, shade=(1.0, 0.88, 1.10)[index], section=[(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)], loop=True))
    middle = ball(0.022, "hair", columns=8, rows=5, shade=0.9)
    return form.merge(middle.moved(by=np.asarray(at) + facing * 0.004))


def ribbon(path, width, stuff, outward, shade=1.0, steps=9, thick=0.12):
    path = curve(path, steps)
    widths = np.full(steps, float(width))
    widths[0] *= 0.5
    return sweep(path, widths, stuff, outward, thick, RIBBON, shade)
