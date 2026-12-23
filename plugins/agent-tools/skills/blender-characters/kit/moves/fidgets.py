"""Finds elbows and knees that fidget. It only looks, see steady.py and reach.py for what helps.

A joint that jolts together with its hand or foot belongs to the move. One that jolts while they
hardly move is what the eye reads as fidgeting. A jolt is how much the way of something changes from
one frame to the next. Elbows are measured as the chest sees them, and knees as the hips do."""
import numpy as np

from kit.moves.sheet import Sheet, at_rest, placed

SEEN = 0.025 ## metres that a joint has to jolt by
ALONE = 2.5 ## how many times more than its hand or foot
SLOW = 0.06 ## metres in a frame. What is faster than this hides its joint
## The joint, what is at the end of the limb, and what the limb hangs from.
LIMBS = {f"{name}_{side}": (f"{joint}_{side}", f"{end}_{side}", root) for name, joint, end, root in (("elbow", "fore", "hand", "ctl_chest"), ("knee", "shin", "foot", "hips")) for side in "rl"}


def look(rig, action):
    """How far joints jolt in metres, by frame, as {"elbow_r": {12: 0.04}, ...}. Calm ones are left out."""
    sheet = Sheet(rig, action)
    with at_rest(rig):
        places = np.array([_limbs(rig, sheet, row) for row in range(len(sheet))])
    first = sheet.first + 1 # which has a frame before it
    if sheet.loops: # it goes on from the end, and the last frame is the first one again
        places, first = np.concatenate([places[-2:-1], places]), sheet.first
    ways = np.diff(places, axis=0)
    joints, ends = np.moveaxis(np.linalg.norm(np.diff(ways, axis=0), axis=-1), -1, 0)
    speeds = np.linalg.norm(ways[:, :, 1], axis=-1)
    fidgets = (joints > SEEN) & (joints > ALONE * ends) & (np.maximum(speeds[:-1], speeds[1:]) < SLOW)
    return {name: {first + int(row): float(joints[row, limb]) for row in np.flatnonzero(fidgets[:, limb])} for limb, name in enumerate(LIMBS) if fidgets[:, limb].any()}


def _limbs(rig, sheet, row):
    """The joint and the end of each limb, seen from what it hangs from."""
    sheet.show(row)
    result = []
    for bones in LIMBS.values():
        joint, end, root = placed(rig, bones)
        own = np.linalg.inv(root)
        result.append([(own @ place[:, 3])[:3] for place in (joint, end)])
    return result
