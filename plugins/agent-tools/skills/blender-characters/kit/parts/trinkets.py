"""Small things to wear in the hair and at the belt."""
import numpy as np

from kit.shapes.form import RIBBON, Form, ball, curve, sweep, unit
from kit.shapes.patch import Pattern, wrap

DIAMOND = [(1, 0), (0, 1), (-1, 0), (0, -1)]
SIX = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]


def quill(at, way, facing, length=0.20, wide=0.026, stuff="pale", shaft="trim"):
    """A feather whose vane bends back, on a shaft with a nib. [way] is where its tip points."""
    at, way, facing = np.asarray(at, float), unit(np.asarray(way, float)), unit(np.asarray(facing, float))
    side = unit(np.cross(way, facing))

    def line(share, aside=0.0, lift=0.0):
        share = np.asarray(share, float)[..., None]
        return at + way * length * share + side * (aside + 0.22 * share**2 * length) + facing * lift

    def vane(across, along):
        """Barbs slant toward the tip, and a few gaps notch the edge."""
        out = np.abs(across)
        swell = np.interp(along, [0, 0.10, 0.35, 0.65, 0.88, 1.0], [0.25, 0.62, 1.0, 0.92, 0.55, 0.02])
        gap = sum(depth * np.clip(1 - np.abs(along - place) / 0.035, 0, 1) for place, depth in ((0.24, 0.30), (0.50, 0.42), (0.74, 0.28)))
        reach = across * wide * swell * (1 - gap * out**2 * np.where(across > 0, 1.0, 0.7))
        return line(np.minimum(along + 0.10 * out, 1.0 + 0.04 * (1 - out)), reach[..., None], (0.10 * wide * (1 - out**2))[..., None])
    alongs = sorted({*np.linspace(0, 1, 13), 0.205, 0.24, 0.275, 0.465, 0.50, 0.535, 0.705, 0.74, 0.775})
    form = wrap(Pattern(np.linspace(-1, 1, 7), np.array(alongs), stuff), vane, 0.002)
    form.merge(sweep(line(np.linspace(-0.42, 0.95, 9), 0.0, 0.003), np.linspace(0.0036, 0.0010, 9), shaft, facing, 1.0, SIX))
    form.merge(sweep(line(np.array([-0.40, -0.48, -0.62]), 0.0, 0.003), [0.0038, 0.0046, 0.0004], shaft, facing, 0.6, DIAMOND))
    return form


def bow(at, facing, wide=0.070, thick=0.018, stuff="accent", tails=0.0):
    """Two loops and a knot."""
    at, facing = np.asarray(at, float), unit(np.asarray(facing, float))
    side = unit(np.cross((0, 1, 0), facing))
    up = np.cross(facing, side)
    form = Form()
    for way in (-1, 1):
        loop = curve([at, at + side * way * wide * 0.45 + up * wide * 0.30 + facing * 0.012, at + side * way * wide + up * wide * 0.22, at + side * way * wide * 0.92 - up * wide * 0.20,
                      at + side * way * wide * 0.4 - up * wide * 0.10 + facing * 0.008, at], 11)
        form.merge(sweep(loop, thick * np.array([0.4, 0.7, 0.9, 1.0, 1.05, 1.05, 1.0, 0.9, 0.75, 0.6, 0.4]), stuff, facing + up * -0.3, 0.16, RIBBON, 0.96))
        if tails:
            path = curve([at, at + side * way * wide * 0.35 - up * tails * 0.5 + facing * 0.010, at + side * way * wide * 0.55 - up * tails], 7)
            form.merge(sweep(path, thick * np.array([0.4, 0.6, 0.7, 0.75, 0.8, 0.85, 0.7]), stuff, facing, 0.12, RIBBON, 0.92))
    return form.merge(ball(thick * 0.72, stuff, at + facing * 0.008, (1.1, 1.0, 0.8), 8, 5, 0.9))


def key(at, length=0.11, facing=(0, 0, -1), stuff="trim"):
    """Hangs down from a ring."""
    at, facing = np.asarray(at, float), unit(np.asarray(facing, float))
    side = unit(np.cross((0, 1, 0), facing))
    form, down = Form(), np.array([0.0, -1.0, 0.0])
    middle = at + down * length * 0.20
    turn = np.linspace(0, 2 * np.pi, 13)[:-1]
    for shift in (-0.5, 0.5):
        ring = middle + np.outer(np.cos(turn) * length * 0.11 + shift * length * 0.20, side) + np.outer(np.sin(turn) * length * 0.13, down)
        form.merge(sweep(ring, length * 0.030, stuff, facing, 1.0, SIX, loop=True))
    form.merge(sweep([middle + down * length * share for share in (0.02, 0.10, 0.78, 0.82)], length * np.array([0.03, 0.036, 0.034, 0.01]), stuff, facing, 1.0, SIX))
    for share, reach in ((0.60, 0.17), (0.73, 0.22)):
        start = middle + down * length * share
        form.merge(sweep([start, start + side * length * 0.03, start + side * length * reach, start + side * length * (reach + 0.005)], length * np.array([0.03, 0.036, 0.036, 0.02]), stuff, facing, 0.8, DIAMOND))
    return form


def chain(places, thick=0.0042, stuff="trim", steps=22):
    """Links are only hinted at by its thickness."""
    path = curve(places, steps)
    return sweep(path, thick * (1 + 0.45 * np.where(np.arange(steps) % 2 == 0, 1, -1)), stuff, (0, 0.3, 1), 1.0, SIX)
