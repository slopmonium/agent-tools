"""Keeps weapons from spinning, and fists from jumping around the handle.

A blade with two equal edges looks the same after half a turn, so of two such poses the closer
one is right. In a swing it turns until its edge leads, and otherwise no more than it must. While it
is planted on the ground it stays as it is. A fist lies on the handle as the forearm wants, which can
change at once when the arm passes along the weapon: it takes its time instead. All of this is
measured as seen from outside."""
import bpy
import numpy as np
from mathutils import Matrix, Quaternion

from kit.moves import paths
from kit.moves.sheet import Sheet, at_rest, placed
from kit.rig import record
from kit.rig.controls import BOTH

FULL = 2 * np.pi ## after which a fist looks the same
STEP = np.radians(4)
SLOW, FAST = 0.10, 0.33 ## of the fastest the tip goes: from where on the edge of a blow counts, and counts fully
STABBED, SWUNG = 0.35, 0.65 ## how much of the way goes sideways: up to here an edge has nothing to lead, from there on it leads fully
AROUND = 7 ## frames before and after a blow
EDGE, OTHERWISE, END = 50.0, 0.05, 1000.0 ## how much the edge counts in a blow, and the old angle outside of it, and where moves meet or it is planted
WEAPON_SMOOTH, FIST_SMOOTH = 40.0, 14.0
CONTROLS = ("ctl_hand_r", "ctl_hand_l", "ctl_grip_r", "ctl_grip_l")


def calm(rig, action):
    """Changes the roll of the weapon and of both fists. Gives how far the weapon and the right
    fist roll, before and after, by frame and in degrees."""
    sheet, held = Sheet(rig, action), record.weapon(rig)
    with at_rest(rig):
        places = _places(rig, sheet)
        weapon, right, left = (_seen(places, *what) for what in (("ctl_hand_r", 0), ("ctl_grip_r", 0), ("ctl_grip_l", 0)))
        new_weapon = _calm_weapon(places, sheet, held, weapon) if held else weapon
        new_right = _smoothed(right, FULL, _fist_weights(np.ones(len(sheet))), FIST_SMOOTH, sheet.loops)
        new_left = _smoothed(left, FULL, _fist_weights(sheet.values("ctl_hand_l", BOTH)[:, 0]), FIST_SMOOTH, sheet.loops)
        turns = sheet.values("ctl_hand_r", "rotation_quaternion")
        for row in range(len(sheet)):
            turns[row] = Quaternion(turns[row]) @ Quaternion((0, 1, 0), new_weapon[row] - weapon[row])
        for row, place in enumerate(_places(rig, sheet)): # the weapon carries the fists, so they are put back
            for side, turn in (("r", new_right[row] - right[row]), ("l", new_left[row] - left[row])):
                rest, hand = rig.data.bones, place[f"ctl_hand_{side}"]
                own = hand @ rest[f"ctl_hand_{side}"].matrix_local.inverted() @ rest[f"ctl_grip_{side}"].matrix_local
                wanted = Matrix.Rotation(turn, 3, hand.to_3x3().col[1]) @ places[row][f"ctl_grip_{side}"].to_3x3()
                sheet.values(f"ctl_grip_{side}", "rotation_quaternion")[row] = (own.to_3x3().inverted() @ wanted).to_quaternion()
    for bone in ("ctl_hand_r", "ctl_grip_r", "ctl_grip_l"):
        sheet.write(bone, "rotation_quaternion")
    return [np.degrees(angles) for angles in (weapon, new_weapon, right, new_right)]


def _calm_weapon(places, sheet, held, weapon):
    look = FULL / held.edges # after which it looks the same
    leading, count = _edge(places, sheet, held.reach)
    return _smoothed(np.where(count > OTHERWISE, weapon + _folded(leading, look), weapon), look, count, WEAPON_SMOOTH, sheet.loops)


def _places(rig, sheet):
    result = []
    for row in range(len(sheet)):
        sheet.show(row)
        result.append({name: Matrix(place) for name, place in zip(CONTROLS, placed(rig, CONTROLS))})
    return result


def _seen(places, bone, column):
    """How far something rolls about the weapon on its way. The bones of hands point along it."""
    total, last = [0.0], None
    for place in places:
        aim = place["ctl_hand_" + bone[-1]].to_3x3().col[1].normalized()
        side = place[bone].to_3x3().col[column]
        side = (side - aim * side.dot(aim)).normalized()
        if last:
            kept = last[0].rotation_difference(aim) @ last[1]
            total.append(total[-1] + np.arctan2(kept.cross(side).dot(aim), kept.dot(side)))
        last = aim, side
    return np.array(total)


def _smoothed(old, period, weights, smooth, loops):
    """The smoothest angles that are the old ones, give or take whole periods, as far as the
    weights ask for it."""
    if np.ptp(old) < STEP:
        return old
    choices = np.arange(np.floor((old.min() - period) / STEP), np.ceil((old.max() + period) / STEP)) * STEP
    cost = weights[:, None] * _folded(choices[None] - old[:, None], period) ** 2 + 1e-5 * choices[None] ** 2
    chosen = choices[paths.best(cost, [choices / STEP], smooth * STEP**2)[:, 0]]
    near = chosen + _folded(old - chosen, period) # the old angle, by the period that was chosen
    count = len(old)
    even = np.diff(np.eye(count), axis=0)
    result = np.linalg.solve(np.diag(weights) + smooth * even.T @ even, weights * near)
    if not loops:
        return result
    # The same pose at both ends reads as different angles where the weapon's way went around something
    open_by = _folded((old[-1] - old[0]) - (result[-1] - result[0]), period)
    return result + open_by * np.linspace(0, 1, count)


def _folded(angle, period):
    return (angle + period / 2) % period - period / 2


def _edge(places, sheet, reach):
    """How far the weapon would have to roll for its edge to lead, and how much that counts."""
    hands = np.array([place["ctl_hand_r"] for place in places])
    ways = np.gradient(hands @ (0, reach, 0, 1), axis=0)[:, :3] if len(hands) > 2 else np.zeros((len(hands), 3))
    for blow in sheet.blows: # where it stops, it still goes the way it came
        ways[blow - sheet.first] = (hands[blow - sheet.first] - hands[blow - sheet.first - 1])[:3] @ (0, reach, 0, 1)
    edges, aims = hands[:, :3, 0], hands[:, :3, 1]
    leading = np.arctan2((np.cross(edges, ways) * aims).sum(1), (edges * ways).sum(1))
    speeds = np.linalg.norm(ways, axis=1)
    along = np.abs((aims * ways).sum(1)) / np.maximum(speeds, 1e-6)
    sideways = np.sqrt(np.clip(1 - along**2, 0, 1))
    share = np.clip((speeds / max(speeds.max(), 1e-6) - SLOW) / (FAST - SLOW), 0, 1) * np.clip((sideways - STABBED) / (SWUNG - STABBED), 0, 1)
    near = np.zeros(len(hands))
    for blow in sheet.blows:
        near[max(blow - sheet.first - AROUND, 0):blow - sheet.first + AROUND + 1] = 1
    weights = OTHERWISE + EDGE * share**2 * (3 - 2 * share) * near
    still = [0, -1, *sheet.planted]
    leading[still], weights[still] = 0.0, END
    return leading, weights


def _fist_weights(holding):
    """A hand that holds nothing stays as it is."""
    weights = np.where(holding > 0.5, 1.0, END)
    weights[[0, -1]] = END
    return weights
