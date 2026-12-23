"""Lets a move end exactly as another begins, so that a game can go from one to the other without
a twitch. Small differences come from tools that change moves one at a time.

A weapon that looks the same after a part of a turn, such as a sword with two edges, may end turned
like that: of all poses that look like the wanted one, the closest counts."""
import numpy as np
from mathutils import Quaternion

from kit.moves.sheet import Sheet
from kit.rig import record
from kit.rig.controls import BOTH

TURN, MOVE = "rotation_quaternion", "location"
ALONG = (0, 1, 0) ## the axis of the bones of both hands that points along the weapon


def gap(rig, action, ready):
    """The largest difference between the last pose of one and the first of the other, in metres
    and in degrees."""
    sheet = Sheet(rig, action)
    metres = degrees = 0.0
    for (bone, kind), wanted in _goal(rig, sheet, Sheet(rig, ready)).items():
        last = sheet.values(bone, kind)[-1]
        if kind == TURN:
            degrees = max(degrees, _degrees(last, wanted))
        elif kind == MOVE:
            metres = max(metres, float(np.linalg.norm(wanted - last)))
    return metres, degrees


def settle(rig, action, ready, frames=12):
    """Over its last frames the action goes into the first pose of another."""
    sheet = Sheet(rig, action)
    count = min(frames, len(sheet) - 1)
    share = np.linspace(0, 1, count + 1)
    share = share * share * (3 - 2 * share)
    for (bone, kind), wanted in _goal(rig, sheet, Sheet(rig, ready)).items():
        values = sheet.values(bone, kind)
        if kind == TURN:
            change = Quaternion(values[-1]).inverted() @ Quaternion(wanted)
            if change.w < 0:
                change.negate()
            for row, part in zip(range(len(values) - count - 1, len(values)), share):
                values[row] = Quaternion(values[row]) @ Quaternion().slerp(change, part)
        else:
            values[-count - 1:] += share[:, None] * (wanted - values[-1])
        sheet.write(bone, kind)


def _goal(rig, sheet, ready):
    """What each control should say in the end."""
    goal = {(bone, kind): ready.values(bone, kind)[0] for bone, kind in sheet.controls()}
    weapon = record.weapon(rig)
    goals = [goal] + [_with_weapon_turned(rig, goal, 2 * np.pi * part / weapon.edges) for part in range(1, weapon.edges if weapon else 1)]
    last = sheet.values("ctl_hand_r", TURN)[-1]
    return min(goals, key=lambda each: _degrees(last, each["ctl_hand_r", TURN]))


def _with_weapon_turned(rig, goal, angle):
    """The weapon carries the fists, so they are turned back."""
    turned, turn = dict(goal), Quaternion(ALONG, angle)
    turned["ctl_hand_r", TURN] = np.array(Quaternion(goal["ctl_hand_r", TURN]) @ turn)
    for side in ("r", "l") if goal["ctl_hand_l", BOTH][0] > 0.5 else ("r",):
        hand, grip = (rig.data.bones[f"ctl_{part}_{side}"].matrix_local.to_quaternion() for part in ("hand", "grip"))
        carried = hand.inverted() @ grip
        turned[f"ctl_grip_{side}", TURN] = np.array(carried.inverted() @ turn.inverted() @ carried @ Quaternion(goal[f"ctl_grip_{side}", TURN]))
    return turned


def _degrees(one, two):
    return float(np.degrees(2 * np.arccos(min(abs(np.dot(one, two)) / (np.linalg.norm(one) * np.linalg.norm(two)), 1.0))))
