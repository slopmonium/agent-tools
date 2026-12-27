"""Tells how elbows and knees bend over one round of a walk or run, which is where stiffness shows.

fidgets.py only finds joints that jolt while their hand or foot is slow. In a run everything is fast, so a leg
that is pulled straight and snaps loose, or an elbow that folds twice in a round, has to be counted here."""
from dataclasses import dataclass

import numpy as np

from kit.moves.sheet import Sheet, at_rest, placed

LIMBS = {f"{name}_{side}": tuple(f"{bone}_{side}" for bone in bones) for name, bones in (("elbow", ("arm", "fore", "hand")), ("knee", ("leg", "shin", "foot"))) for side in "lr"}
SEEN = 8.0 ## degrees that a joint has to bend and stretch again to be counted
STRAIGHT = 8.0 ## degrees. A knee that bends less has been pulled straight
SNAPS = 10.0 ## degrees between two frames, more than an elbow gives way that is thrown by its shoulder
CARRIES = 80.0 ## degrees. An elbow that is always bent more holds something up, and may shake with every step


@dataclass(frozen=True)
class Bend:
    """Degrees at least, at most and between two frames, and how many times it bends in a round."""
    least: float
    most: float
    step: float
    times: int


def look(rig, action):
    """A Bend for each elbow and knee, as {"elbow_l": Bend, ...}. The action has to be a loop."""
    sheet = Sheet(rig, action)
    with at_rest(rig):
        rows = np.array([_bends(rig, sheet, row) for row in range(len(sheet) - 1)]) # the last frame is the first one again
    return {name: Bend(float(row.min()), float(row.max()), float(np.abs(row - np.roll(row, 1)).max()), rounds(row)) for name, row in zip(LIMBS, rows.T)}


def told(bends):
    """What is wrong, or else nothing."""
    result = []
    for name, bend in bends.items():
        if name.startswith("knee") and bend.least < STRAIGHT:
            result.append(f"{name} is pulled straight ({bend.least:.0f} degrees) and then bends by {bend.step:.0f} in a frame")
        if name.startswith("elbow") and bend.least < CARRIES:
            if bend.times > 1:
                result.append(f"{name} bends {bend.times} times in a round, between {bend.least:.0f} and {bend.most:.0f} degrees")
            if bend.step > SNAPS:
                result.append(f"{name} snaps by {bend.step:.0f} degrees in a frame, up to {bend.most:.0f}")
    return result


def rounds(angles):
    """How many times angles that go round rise and fall again, by more than SEEN."""
    start = int(np.argmin(angles))
    low = high = angles[start]
    rising, times = False, 0
    for angle in np.roll(angles, -start):
        if rising:
            high = max(high, angle)
            if angle < high - SEEN:
                rising, low = False, angle
        else:
            low = min(low, angle)
            if angle > low + SEEN:
                rising, high, times = True, angle, times + 1
    return times


def _bends(rig, sheet, row):
    sheet.show(row)
    result = []
    for bones in LIMBS.values():
        root, joint, end = (place[:3, 3] for place in placed(rig, bones))
        upper, lower = joint - root, end - joint
        result.append(np.degrees(np.arccos(np.clip(upper @ lower / np.linalg.norm(upper) / np.linalg.norm(lower), -1, 1))))
    return result
