"""How far the fingers are bent. Hands are modelled as fists or open, see parts/hands.py, and a move
only says how much of a fist it wants: 1 closed, 0 open and at ease, below 0 stretched."""
import numpy as np
from mathutils import Quaternion, Vector

from kit.axes import TURN
from kit.rig import record

## Degrees about the figure's Z axis from a fist to a hand at ease, and from an open hand to a fist.
OPENED = {"fingers": 48, "tips": 62, "thumb": -28}
CLOSED = {"fingers": -62, "tips": -88, "thumb": 34}


def bends(rig, curl, side):
    """Degrees for each joint as if it were the right hand. The left one's are the other way round."""
    if record.open_hands(rig, side):
        return {joint: degrees * curl for joint, degrees in CLOSED.items()}
    return {joint: degrees * (1 - curl) for joint, degrees in OPENED.items()}


def curl(rig, sign, side):
    """Reads it back from the joints."""
    bone = rig.pose.bones[f"fingers_{side}"]
    axis = bone.bone.matrix_local.to_3x3().inverted() @ (TURN.to_3x3() @ Vector((0, 0, 1)))
    turn = Quaternion(bone.rotation_quaternion)
    if turn.w < 0:
        turn.negate()
    degrees = np.degrees(2 * np.arctan2(Vector(turn[1:]).dot(axis), turn.w)) * sign
    return float(degrees / CLOSED["fingers"] if record.open_hands(rig, side) else 1 - degrees / OPENED["fingers"])
