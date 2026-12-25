"""Key poses for what walks on four legs. They are written like those for people, as a Keyed from
poses.py, with HIT, REST and by(), but name other parts:

    body                metres that the trunk is away from where it stands, X to its right, Y up, forward is -Z
    lean                degrees that all of it turns about its middle
    hips, chest, head   degrees that these turn further. The head keeps its direction when the chest turns
    hand_l, hand_r      metres that a front paw is away from where it stands
    foot_l, foot_r      the same for the hind paws
    nape                metres that the neck slides out of the trunk with the head, as a tortoise's does. Into it is +Z
    sole_hand_l, ...    degrees that a paw turns about its ball. -50 about X lifts the heel, and the toes stay down
    away                metres that all of it, paws too, is away from where it stands
    jaw, ear_l, ...     degrees that any other joint turns against the one it hangs from

Degrees are about X (positive lifts the nose), Y (positive turns to the left) and Z (positive falls
to the left). Paws stay where they are while the trunk moves. Shoulders and toes go along with
their paws where they have no keys. REST is the first frame of the move "ready", and in that move
itself it is the way the beast was modelled."""
import numpy as np
from mathutils import Quaternion, Vector

from kit.axes import TURN
from kit.body.skin import smooth
from kit.moves.poses import REST, track, turned, turned_by, value_of
from kit.rig import paws

PAWS = ("hand_l", "hand_r", "foot_l", "foot_r")
SOLE = "sole_"
MOVED = {"away": "ctl_root", "body": "ctl_body", "nape": "ctl_head", **{paw: f"ctl_{paw}" for paw in PAWS}} ## parts that are places, and their controls
TURNING = {"lean": "ctl_body", "hips": "ctl_hips", "chest": "ctl_chest", "head": "ctl_head", **{SOLE + paw: f"ctl_{paw}" for paw in PAWS}}
TOES = {"hand": "fingers", "foot": "toes"}
## These are for a beast as tall as HOUND, and grow with its size.
THICK = 0.03 ## metres that a paw rises by while its heel is up, so that it rolls over its toes instead of into the ground
CLAWS = 2.0 ## how much longer toes are with their claws
FOLLOWING, FURTHEST = 95.0, 30.0 ## degrees that a shoulder turns for each metre its paw goes, and at most


def parts(beast):
    """Each part and the control or joint that it moves."""
    own = {name: name for name in beast.own + [f"{joint}_{side}" for joint in paws.DIRECT for side in "lr"]}
    return MOVED, TURNING | own


def at_ease(beast):
    """Every part as the beast was modelled."""
    moved, turning = parts(beast)
    return {part: (0.0, 0.0, 0.0) for part in (*moved, *turning)}


def drawn(keyed, beast, ready):
    """What each part does in each frame. [ready] is what REST means."""
    unknown = set(keyed.keys) - set(ready)
    if unknown:
        raise ValueError(f"No part is called {', '.join(sorted(unknown))}. There are {', '.join(ready)}")
    at = {part: track([(key[0], value_of(key[1], rest), *key[2:]) for key in keyed.keys.get(part, [(0, REST)])], keyed.last, keyed.loop) for part, rest in ready.items()}
    for paw in PAWS:
        at[paw][:, 1] += THICK * beast.size * np.sin(np.radians(np.clip(-at[SOLE + paw][:, 0], 0, 90)))
    joints = beast.skeleton([])
    for side in "lr":
        for limb, toes in TOES.items():
            if f"{toes}_{side}" not in keyed.keys:
                joint = joints[f"{toes}_{side}"]
                long = CLAWS * float(np.linalg.norm(np.array(joint.to) - np.array(joint.at)))
                at[f"{toes}_{side}"] = _staying_down(at[f"{limb}_{side}"] + at["away"], at[f"{SOLE}{limb}_{side}"], beast.size, long)
        if f"shoulder_{side}" not in keyed.keys:
            ahead = at["body"][:, 2] - at[f"hand_{side}"][:, 2]
            at[f"shoulder_{side}"] = np.stack([np.clip(ahead * FOLLOWING / beast.size, -FURTHEST, FURTHEST), 0 * ahead, 0 * ahead], axis=1)
    return at


def about(keyed):
    """What acts.written has to know about it."""
    keys = keyed.main or sorted({key[0] for key in keyed.keys.get("body", [(0,)])} | {0, keyed.last, *keyed.blows})
    return {"keys": keys, "blows": keyed.blows, "loop": keyed.loop} | ({"stride": keyed.stride} if keyed.stride else {})


def channels(rig, beast, at):
    """The same as values of the controls."""
    moved, turning = parts(beast)
    result = {}
    for part, control in moved.items():
        own = _own(rig, control)
        result[control, "location"] = [(own @ Vector(place))[:] for place in at[part]]
    for part, control in turning.items():
        own = _own(rig, control)
        result[control, "rotation_quaternion"] = [(own @ turned(degrees) @ own.inverted()).to_quaternion()[:] for degrees in at[part]]
    return result


def described(rig, beast, sheet):
    """The first frame of a move in the words of a pose."""
    moved, turning = parts(beast)
    known, result = set(sheet.controls()), at_ease(beast)
    for part, control in moved.items():
        if (control, "location") in known:
            result[part] = (_own(rig, control).inverted() @ Vector(sheet.values(control, "location")[0]))[:]
    for part, control in turning.items():
        if (control, "rotation_quaternion") in known:
            own, turn = _own(rig, control), Quaternion(sheet.values(control, "rotation_quaternion")[0]).normalized().to_matrix()
            result[part] = turned_by(own.inverted() @ turn @ own)
    return result


def both(part, keys):
    """The keys of a part of the right side, and the same for the left."""
    sign = np.array((-1, 1, 1) if part in ("hand", "foot") else (1, -1, -1))
    def other(value):
        return value if value is REST or not isinstance(value, tuple) else tuple(float(each) for each in sign * value)
    return {f"{part}_r": keys, f"{part}_l": [(key[0], other(key[1]), *key[2:]) for key in keys]}


def carried(beast, paw, body, lean, further=(0, 0, 0)):
    """Where a paw is that hangs from the trunk instead of standing, as in a leap or a fall, and
    how it is turned. [further] is added as the trunk sees it."""
    joints = beast.skeleton([])
    stands = Vector(joints[paw].to)
    middle = Vector(paws.middle({name: (np.array(joint.at), np.array(joint.to)) for name, joint in joints.items()}))
    place = turned(lean) @ (stands + Vector(further) - middle) + middle + Vector(body)
    return tuple(place - stands), tuple(lean)


def swaying(last, middle, size, rounds=1, late=0.0, step=4):
    """Keys that swing about a value in whole rounds of a loop. What hangs from something else is
    [late] by a share of a round."""
    middle, size = np.array(middle, float), np.array(size, float)
    return [(frame, tuple(float(each) for each in middle + size * np.sin(2 * np.pi * (rounds * frame / last - late)))) for frame in range(0, last, step)]


def _staying_down(place, sole, size, long):
    """Toes lie flat while the heel comes up, as long as the paw is near the ground. Above it they
    bend as far as they have to, so that [long] ones do not reach into it."""
    lifted = np.maximum(-sole[:, 0], 0.0)
    down = 1.0 - smooth(0.03 * size, 0.12 * size, place[:, 1])
    room = np.degrees(np.arcsin(np.clip(place[:, 1] / long, 0.0, 1.0)))
    return np.stack([np.maximum(lifted * down, lifted - room), 0 * down, 0 * down], axis=1)


def _own(rig, bone):
    """Turns directions of the figure into those of a bone at rest."""
    return rig.data.bones[bone].matrix_local.to_3x3().inverted() @ TURN.to_3x3()
