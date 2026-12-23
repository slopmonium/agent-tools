"""Keeps elbows from fidgeting.

With shoulder and hand where they are, an elbow can still swing around the line between them, and
IK puts it wherever its control points. Changes that were found frame by frame, as by untangle.py,
can point it to and fro. This lets it swing evenly instead, and hands stay where they are."""
import numpy as np
from mathutils import Matrix, Vector

from kit.moves.sheet import Sheet, at_rest, placed

SMOOTH = 60.0 ## how much evenness counts against the way it was
BLOW, AROUND = 12.0, 2 ## how much more a blow stays as it was, and for how many frames around it
END = 1e4 ## moves go on from their ends
BENT = 0.10 ## metres from the line at which where an elbow points counts fully. A straight arm points nowhere
OUT = 0.5 ## how far from the line the control goes
CLEARLY = 0.05 ## metres from the line from which on one sees where an elbow points
ROUND = np.radians(300) ## no elbow swings this far one way


def calm(rig, action):
    """Gives the worst jolt of each elbow before and after, in metres, as {"r": (before, after), ...}."""
    sheet, told = Sheet(rig, action), {}
    with at_rest(rig):
        for side in "rl":
            before = _arms(rig, sheet, side)
            turns = _swing(before)
            wanted = _even(turns, _weights(before, sheet), sheet.loops)
            for row, (arm, turn) in enumerate(zip(before, wanted - turns)):
                _point(rig, sheet, row, side, arm, turn)
            told[side] = _jolt(before), _jolt(_arms(rig, sheet, side))
    for side in "rl":
        sheet.write(f"ctl_elbow_{side}", "location")
    return told


def circling(rig, action):
    """The elbows that go all the way around the arm instead of the short way back, and the frames
    in which they do, as {"r": (first, last), ...}. Making them steady only spreads it out."""
    sheet, found = Sheet(rig, action), {}
    with at_rest(rig):
        for side in "rl":
            arms = _arms(rig, sheet, side)
            bent = np.array([np.linalg.norm(_aside(arm)[0]) > CLEARLY for arm in arms])
            turns = np.append(0.0, np.cumsum(np.diff(_swing(arms)) * (bent[1:] & bent[:-1])))
            apart = np.triu(np.abs(turns[None] - turns[:, None]))
            if apart.max() > ROUND:
                rows = np.argwhere(apart > ROUND)
                found[side] = tuple(int(row) + sheet.first for row in rows[np.argmin(rows[:, 1] - rows[:, 0])])
    return found


def _arms(rig, sheet, side):
    """Shoulder, elbow and hand in each frame, and where the chest is."""
    result = []
    for row in range(len(sheet)):
        sheet.show(row)
        upper, lower, hand, chest = placed(rig, (f"arm_{side}", f"fore_{side}", f"hand_{side}", "ctl_chest"))
        result.append((upper[:3, 3], lower[:3, 3], hand[:3, 3], chest))
    return result


def _aside(arm):
    """The way from the line between shoulder and hand to the elbow, as the chest sees it, and that line."""
    shoulder, elbow, hand, chest = arm
    line = (hand - shoulder) / np.linalg.norm(hand - shoulder)
    out = elbow - shoulder - line * np.dot(elbow - shoulder, line)
    return chest[:3, :3].T @ out, chest[:3, :3].T @ line


def _swing(arms):
    """How far the elbow has swung about that line since the first frame, in radians."""
    total, last = [0.0], None
    for out, line in map(_aside, arms):
        out, line = Vector(out), Vector(line)
        if last:
            kept = last[1].rotation_difference(line) @ last[0]
            total.append(total[-1] + np.arctan2(kept.cross(out).dot(line), kept.dot(out)))
        last = out, line
    return np.array(total)


def _weights(arms, sheet):
    weights = np.clip([np.linalg.norm(_aside(arm)[0]) / BENT for arm in arms], 0.02, 1.0) ** 2
    for blow in sheet.blows:
        weights[max(blow - sheet.first - AROUND, 0):blow - sheet.first + AROUND + 1] *= BLOW
    if not sheet.loops:
        weights[[0, -1]] = END
    return weights


def _even(turns, weights, loops):
    """The smoothest swing near the old one. In a loop it goes on from the end to the start."""
    count = len(turns)
    if loops: # the last frame is the first one again
        drift = (turns[-1] - turns[0]) * np.arange(count) / (count - 1)
        flat, ring = (turns - drift)[:-1], np.eye(count - 1)
        second = np.roll(ring, 1, axis=1) - 2 * ring + np.roll(ring, -1, axis=1)
        even = np.linalg.solve(np.diag(weights[:-1]) + SMOOTH * second.T @ second, weights[:-1] * flat)
        return np.append(even, even[0]) + drift
    second = np.diff(np.eye(count), n=2, axis=0)
    return np.linalg.solve(np.diag(weights) + SMOOTH * second.T @ second, weights * turns)


def _point(rig, sheet, row, side, arm, turn):
    """Puts the control where the elbow should point, [turn] further around."""
    shoulder, _elbow, hand, chest = arm
    out, line = _aside(arm)
    out = Matrix.Rotation(turn, 3, Vector(line)) @ Vector(out).normalized()
    place = (shoulder + hand) / 2 + chest[:3, :3] @ np.array(out) * OUT
    rest = rig.data.bones
    own = Matrix(chest) @ rest["ctl_chest"].matrix_local.inverted() @ rest[f"ctl_elbow_{side}"].matrix_local
    sheet.values(f"ctl_elbow_{side}", "location")[row] = own.inverted() @ Vector(place)


def _jolt(arms):
    """How much the elbow's way changes in a frame at worst, as the chest sees it."""
    ways = np.array([(np.linalg.inv(chest) @ np.append(elbow, 1.0))[:3] for _shoulder, elbow, _hand, chest in arms])
    return float(np.linalg.norm(np.diff(ways, 2, axis=0), axis=1).max(initial=0.0))
