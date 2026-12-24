"""Long hair that hangs behind the head and in front of the shoulders. It swings on a sheet of joints."""
import numpy as np

from kit.body.skin import hanging
from kit.body.standard import CHIN, HEAD_SIZE, HIP_HEIGHT, Sheet
from kit.parts import hair, head
from kit.shapes.form import LOCK, Form, curve, sweep, unit
from kit.shapes.piece import Piece


def sheet(length=0.62, columns=(38.0, 105.0, 142.0, 180.0, 218.0, 255.0, 322.0), rows=4, title="hair", width=0.110, depth=0.100, spread=1.35):
    """Joints for hair that ends so far below the chin, in heads' measures. Columns below 90 and
    above 270 degrees are for locks that hang in front."""
    result = []
    for step in range(rows + 1):
        along = step / rows
        up = 0.085 - (length + 0.085) * along
        wide = 1 + (spread - 1) * along
        result.append((HIP_HEIGHT + 0.52 + CHIN[1] + up * HEAD_SIZE, width * wide * HEAD_SIZE, depth * (1 + 0.35 * along) * HEAD_SIZE, CHIN[2] + 0.012 + 0.010 * along))
    return Sheet(title, "head", list(columns), result)


def tail_sheet(path, title="hair"):
    """One chain of joints along a braid or a tail that begins at the first place of [path], in heads'
    measures. The joints lie inside it, so that it bends without being sheared."""
    result = [(HIP_HEIGHT + 0.52 + CHIN[1] + up * HEAD_SIZE, 0.05, back * HEAD_SIZE, CHIN[2]) for _, up, back in path]
    return Sheet(title, "head", [180.0], result)


def strand(places, width, stuff="hair", depth=0.40, steps=14, shade=1.0, start=0.60, full=0.30, sharp=0.62, wave=0.0, turns=1.6, seed=0.0):
    """A long lock through places on the head, see hair.lock, that ends in a long point. [wave] is
    how far it swings to the sides, in degrees."""
    places = np.asarray(places, float)
    along = np.linspace(0, len(places) - 1, len(places) * 3)
    fine = np.stack([np.interp(along, np.arange(len(places)), places[:, i]) for i in range(3)], axis=-1)
    share = np.linspace(0, 1, len(fine))
    fine[:, 0] += wave * np.sin(share * np.pi * 2 * turns + seed) * share**0.7
    path = curve(curve([hair.on_head(*place) for place in fine], steps * 2), steps)
    share = np.linspace(0, 1, steps)
    taper = np.where(share < full, start + (1 - start) * np.sin(share / full * np.pi / 2), np.maximum(1 - ((share - full) / (1 - full)) ** 2.0, 0) ** sharp)
    shades = np.repeat(shade * np.interp(share[1:-1], [0, 0.4, 1], [0.90, 1.0, 1.05]), len(LOCK))
    return sweep(path, width * taper, stuff, _level, depth, LOCK, np.concatenate([shades, [shade * 0.9, shade * 1.05]]))


def _level(point):
    """Away from the line through the head, for hair that hangs beside the body."""
    return unit((point - hair.MIDDLE) * (1, 0.0 if point[1] < 0.06 else 0.6, 1))


def _hanging_round(points):
    """What hangs is shaded like one smooth fall."""
    return hair.as_one(head.unplaced(points))


def falling(form, on):
    """A form of strands as a piece that swings on a sheet."""
    return Piece(head.placed(form), "head", hanging(on), rounded=_hanging_round)
