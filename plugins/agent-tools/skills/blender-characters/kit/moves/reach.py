"""Keeps arms from snapping straight.

IK can only stretch an arm until it is straight. A hand that is asked to go further stays behind, and
because the last centimetres of its way open the elbow by a third of a turn, the elbow snaps when
the hand comes and goes. Here a hand slows down before the end of its reach and never quite gets
there. If the left hand is on the weapon, the weapon comes closer, but not while it is planted on the
ground."""
import numpy as np
from mathutils import Vector

from kit.moves.sheet import Sheet, at_rest, placed
from kit.rig.controls import BOTH

SOFT, MOST = 0.94, 0.993 ## shares of the arm's length: from where a hand slows down, and what it never passes
TOO_FAR = 0.997 ## a move that never gets there is left alone
FADE = 5 ## frames in which it begins and ends around those that have to stay
ROUNDS = 6


def ease(rig, action):
    """Gives how far each hand was asked to go beyond the arm's length, before and after, in metres,
    as {"r": (before, after), ...}."""
    sheet, told = Sheet(rig, action), {}
    with at_rest(rig):
        before = {side: _asked(rig, sheet, side) for side in "rl"}
        far = [side for side in "rl" if before[side].max() > TOO_FAR]
        for _round in range(ROUNDS if far else 0):
            for side in "rl":
                _bring_closer(rig, sheet, side)
        after = {side: _asked(rig, sheet, side) for side in "rl"}
    if far:
        for side in "rl":
            sheet.write(f"ctl_hand_{side}", "location")
    return {side: tuple(max(asked[side].max() - 1.0, 0.0) * _length(rig, side) for asked in (before, after)) for side in "rl"}


def soft(share):
    """What becomes of a distance, both as shares of the arm's length."""
    left = MOST - SOFT
    return share if share <= SOFT else SOFT + left * (1 - np.exp(-(share - SOFT) / left))


def _length(rig, side):
    return sum(rig.data.bones[f"{part}_{side}"].length for part in ("arm", "fore"))


def _asked(rig, sheet, side):
    """How far away the hand should be in each frame, as a share of the arm's length."""
    result = []
    for row in range(len(sheet)):
        sheet.show(row)
        shoulder, wrist = placed(rig, (f"arm_{side}", f"help_wrist_{side}"))
        result.append(np.linalg.norm(wrist[:3, 3] - shoulder[:3, 3]) / _length(rig, side))
    return np.array(result)


def _bring_closer(rig, sheet, side):
    ends = [] if sheet.loops else [0, len(sheet) - 1] # so that a move still joins others
    free, weapon = _yielding(len(sheet), ends), _yielding(len(sheet), [*ends, *sheet.planted])
    for row in range(len(sheet)):
        sheet.show(row)
        shoulder, wrist = (place[:3, 3] for place in placed(rig, (f"arm_{side}", f"help_wrist_{side}")))
        way = shoulder - wrist
        share = np.linalg.norm(way) / _length(rig, side)
        if share <= SOFT:
            continue
        shift = way * (1 - soft(share) / share)
        on_weapon = float(sheet.values("ctl_hand_l", BOTH)[row][0]) if side == "l" else 1.0
        for hand, part in (("r", on_weapon * weapon[row]), ("l", (1.0 - on_weapon) * free[row])):
            _move(rig, sheet, row, f"ctl_hand_{hand}", shift * part)


def _yielding(count, still):
    """How far each frame may change, from 0 to 1. Those that have to stay are [still]."""
    return np.min([np.ones(count), *(np.abs(np.arange(count) - row) / FADE for row in still)], axis=0)


def _move(rig, sheet, row, bone, shift):
    if np.linalg.norm(shift) < 1e-6:
        return
    own = rig.data.bones[bone]
    turn = own.matrix_local.to_3x3()
    if own.parent:
        turn = rig.pose.bones[own.parent.name].matrix.to_3x3() @ own.parent.matrix_local.to_3x3().inverted() @ turn
    sheet.values(bone, "location")[row] += np.array(turn.inverted() @ Vector(shift))
