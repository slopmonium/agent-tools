"""Gives a still pose some life: breathing, weight that shifts, legs that drift in a fall. Each
control swings about its pose in whole rounds, so the loop closes by itself."""
from dataclasses import dataclass

import numpy as np
from mathutils import Quaternion, Vector

from kit.moves import curves
from kit.moves.sheet import Sheet

TOLERANCE = 0.0015
MOVE, TURN = "location", "rotation_quaternion"


@dataclass(frozen=True)
class Wave:
    bone: str
    ## MOVE along or TURN about one of the bone's own axes (0, 1 or 2), by metres or degrees to each side.
    kind: str
    axis: int
    size: float
    ## How many times in one loop, and how much later than others as a share of a round. What hangs
    ## from something else follows it a little later.
    rounds: int = 1
    late: float = 0.0


@dataclass(frozen=True)
class Loop:
    last: int
    waves: tuple


def breathing(last=264, deep=1.0):
    """For a ready pose: two breaths, while the weight goes from one foot to the other and back."""
    return Loop(last, tuple(Wave(bone, kind, axis, size * deep, rounds, late) for bone, kind, axis, size, rounds, late in (
        ("ctl_chest", TURN, 0, -1.5, 2, 0.0), ("ctl_chest", TURN, 1, 0.9, 1, 0.1), ("ctl_head", TURN, 0, 0.8, 2, 0.12), ("ctl_head", TURN, 1, -1.6, 1, 0.2),
        ("ctl_hips", MOVE, 0, 0.007, 1, 0.0), ("ctl_hips", MOVE, 1, 0.0035, 2, 0.0), ("ctl_hips", TURN, 1, 0.7, 1, 0.05),
        ("ctl_hand_r", MOVE, 2, 0.007, 2, 0.07), ("ctl_hand_r", MOVE, 0, 0.004, 1, 0.12), ("ctl_hand_r", TURN, 0, 0.9, 2, 0.14), ("ctl_hand_r", TURN, 2, 0.6, 1, 0.2),
        ("ctl_hand_l", MOVE, 2, 0.007, 2, 0.09), ("ctl_hand_l", MOVE, 0, 0.004, 1, 0.15),
        ("shoulder_l", TURN, 2, 1.6, 2, 0.03), ("shoulder_r", TURN, 2, -1.6, 2, 0.03))))


def drifting(last=48, deep=1.0):
    """For a fall: hands and feet are carried by the air, never together."""
    return Loop(last, tuple(Wave(bone, kind, axis, size * deep, rounds, late) for bone, kind, axis, size, rounds, late in (
        ("ctl_chest", TURN, 0, 1.6, 1, 0.0), ("ctl_head", TURN, 0, -1.2, 1, 0.15), ("ctl_hand_l", MOVE, 2, 0.022, 1, 0.1), ("ctl_hand_l", MOVE, 0, 0.014, 2, 0.2),
        ("ctl_hand_r", TURN, 0, 2.0, 1, 0.2), ("ctl_hand_r", MOVE, 2, 0.010, 1, 0.12), ("ctl_foot_l", MOVE, 2, 0.020, 1, 0.05), ("ctl_foot_r", MOVE, 2, 0.020, 1, 0.5),
        ("ctl_foot_l", TURN, 0, 3.0, 1, 0.15), ("ctl_foot_r", TURN, 0, 3.0, 1, 0.6), ("ctl_hips", TURN, 2, 0.8, 1, 0.1))))


def swing(rig, action, loop):
    """The action becomes a loop around its first frame."""
    sheet, count = Sheet(rig, action), loop.last + 1
    share = np.arange(count) / loop.last
    for bone, kind in sheet.controls():
        first = sheet.values(bone, kind)[0]
        values, still = np.repeat(first[None], count, axis=0), True
        for wave in loop.waves:
            if (wave.bone, wave.kind) != (bone, kind):
                continue
            still = False
            # Starts from the pose itself, whenever in its round it is.
            amount = np.sin(2 * np.pi * (share * wave.rounds - wave.late)) + np.sin(2 * np.pi * wave.late)
            if kind == MOVE:
                values[:, wave.axis] += amount * wave.size
            else:
                about = Vector(np.eye(3)[wave.axis])
                for row in range(count):
                    values[row] = Quaternion(values[row]) @ Quaternion(about, np.radians(wave.size) * amount[row])
        path = sheet.path(bone, kind)
        for curve in [curve for curve in action.fcurves if curve.data_path == path]:
            action.fcurves.remove(curve)
        curves.write(action, path, bone, values, [0] if still else curves.fit(values, range(0, count, max(loop.last // 8, 1)), TOLERANCE))
    action.use_frame_range, action.frame_start, action.frame_end, action.use_cyclic = True, 0, loop.last, True
    action["loop"] = True
