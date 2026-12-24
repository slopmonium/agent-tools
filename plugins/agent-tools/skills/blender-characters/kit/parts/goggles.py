"""Goggles, pushed up over the forehead or worn on the eyes. In chin coordinates, like the head."""
import numpy as np

from kit.body.skin import HEAD
from kit.parts import hair, head
from kit.shapes.form import Form, ball, curve, sweep, unit
from kit.shapes.piece import Piece

EIGHT = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]
STRAP = [(-1, 0), (-0.8, 1), (0.8, 1), (1, 0), (0.8, -1), (-0.8, -1)]


def goggles(height=0.196, back=0.150, aside=20.0, out=0.016, size=0.027, strap="leather", rim="trim", glass="glass"):
    """Two round glasses [aside] degrees from the middle, on a strap that runs to [back] behind the head."""
    form = Form()
    angles = np.linspace(-180, 180, 41)[:-1]
    level = np.interp(np.abs(angles), [0, 40, 180], [height, height, back])
    path = np.array([hair.on_head(at, up, out * 0.50) for at, up in zip(angles, level)])
    form.merge(sweep(path, 0.0105, strap, lambda _p: (0, 1, 0), 1.0, [(y * 0.32, x) for x, y in STRAP], 0.95, loop=True))
    for side in (-1, 1):
        at = hair.on_head(aside * side, height, out)
        facing = unit((at - hair.MIDDLE) * (1.0, 0.35, 1.0))
        up = unit(np.cross(np.cross(facing, (0, 1, 0)), facing))
        across = np.cross(up, facing)
        turn = np.linspace(0, 2 * np.pi, 17)[:-1]
        ring = at + np.outer(np.cos(turn) * size, across) + np.outer(np.sin(turn) * size * 0.92, up)
        form.merge(sweep(ring, 0.0062, rim, facing, 1.25, EIGHT, loop=True))
        lens = ball(size * 0.98, glass, columns=14, rows=7)
        form.merge(lens.moved(by=at + facing * 0.001, turn=np.stack([across, up, facing], axis=1) * (1.0, 0.92, 0.34)))
    bridge = curve([hair.on_head(-aside + 8, height, out + 0.004), hair.on_head(0, height + 0.003, out + 0.006), hair.on_head(aside - 8, height, out + 0.004)], 7)
    form.merge(sweep(bridge, [0.003, 0.0058, 0.0062, 0.0062, 0.0062, 0.0058, 0.003], rim, (0, 0, -1), 1.0, EIGHT))
    return [Piece(head.placed(form), "head", HEAD)]
