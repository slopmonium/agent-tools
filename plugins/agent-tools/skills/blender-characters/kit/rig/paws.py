"""What an animator moves of something on four legs. Paws are places on the floor that bend the legs,
hips, chest and head turn on their own, and jaw, ears, tail and the like are turned directly."""
import numpy as np

from kit.rig import making
from kit.rig.armature import editing

AWAY = 0.35 ## how far behind an elbow and before a knee their controls are
DIRECT = ("shoulder", "fingers", "toes") ## joints that are turned directly, besides those of its own
TURNED = "jaw, ears, tail, toes, shoulders"
## Which control turns a joint, and how much of its turn the joint takes.
TURNS = {"waist": ("ctl_chest", 0.5), "torso": ("ctl_chest", 1.0), "neck": ("ctl_head", 0.5), "head": ("ctl_head", 1.0)}
## For each pair of legs: its joints from the body down, its control, and the one its middle points to.
LEGS = ((("arm", "fore", "hand", "fingers"), "ctl_hand", "ctl_elbow"), (("leg", "shin", "foot", "toes"), "ctl_foot", "ctl_knee"))


def add(rig, beast):
    """Adds the controls to the skeleton of a beast, and what makes it follow them."""
    joints = {name: (np.array(joint.at), np.array(joint.to)) for name, joint in beast.skeleton([]).items()}
    size = beast.size
    turns = {joint: control for joint, (control, _share) in TURNS.items()}
    for (_upper, _lower, paw, _toes), control, _toward in LEGS:
        turns |= {f"{paw}_{side}": f"{control}_{side}" for side in "lr"}
    places = _places(joints, size)
    # A joint copies a helper that lies as it does itself, so that nothing moves until a control does.
    places |= {f"help_{joint}": (control, *joints[joint], "", 0) for joint, control in turns.items()}
    own = [(name, "ring", 0.45) for name in beast.own]
    making.build(rig, places, own + [(f"{joint}_{side}", "ring", 1.0) for joint in DIRECT for side in "lr"], TURNED)
    _follow(rig, turns)
    # The neck goes wherever its control does, so that a head can be drawn into a shell.
    # Blender holds on to a bone that is attached to its parent.
    with editing(rig):
        rig.data.edit_bones["neck"].use_connect = False
    making.copy(rig, "neck", "COPY_LOCATION", "help_neck")


def middle(joints):
    """What the trunk turns about, between hips and neck. [joints] are {name: (place, where it points to)}."""
    hips, neck = joints["hips"][0], joints["neck"][0]
    return np.array((0, hips[1], (hips[2] + neck[2]) / 2))


def _places(joints, size):
    """Name: parent, place, where it points to, the shape it is shown as and how large."""
    hips, waist, neck = joints["hips"], joints["waist"], joints["neck"]
    around = middle(joints)
    result = {
        "ctl_root": ("", np.zeros(3), np.array((0, 0, -0.30 * size)), "floor", 0.60 * size),
        "ctl_body": ("ctl_root", around, around + (0, 0.15 * size, 0), "ring", 0.42 * size),
        "ctl_hips": ("ctl_body", *hips, "ring", 0.20 * size),
        "help_spine": ("ctl_body", *waist, "", 0),
        "ctl_chest": ("help_spine", *waist, "chest", 0.22 * size),
        "help_nape": ("ctl_body", *neck, "", 0),
        "ctl_head": ("help_nape", *neck, "crown", 0.16 * size),
    }
    for (upper, lower, paw, _toes), control, toward in LEGS:
        for side in "lr":
            hip, (heel, ball) = joints[f"{upper}_{side}"][0], joints[f"{paw}_{side}"]
            bend = joints[f"{lower}_{side}"][0]
            aside = bend + _out(hip, bend, heel) * AWAY * size
            result |= {
                # It turns about the ball of the paw, so that the heel can be lifted off the floor.
                f"{control}_{side}": ("ctl_root", ball, ball + (0, 0, -0.10 * size), "sole", 0.13 * size),
                f"help_{control[4:]}_heel_{side}": (f"{control}_{side}", heel, ball, "", 0),
                f"{toward}_{side}": ("ctl_body", aside, aside + (0, 0, 0.06 * size), "dot", 0.03 * size),
            }
    return result


def _out(start, bend, end):
    """The way a leg is bent, seen from the straight line between its ends."""
    line = (end - start) / np.linalg.norm(end - start)
    way = bend - start - line * ((bend - start) @ line)
    return way / np.linalg.norm(way)


def _follow(rig, turns):
    making.copy(rig, "hips", "COPY_TRANSFORMS", "ctl_hips")
    making.copy(rig, "help_spine", "COPY_LOCATION", "hips").head_tail = 1.0
    making.copy(rig, "help_nape", "COPY_LOCATION", "torso").head_tail = 1.0
    for (upper, lower, _paw, _toes), control, toward in LEGS:
        for side in "lr":
            making.bend(rig, f"{upper}_{side}", f"{lower}_{side}", f"help_{control[4:]}_heel_{side}", f"{toward}_{side}")
    for joint in turns:
        making.copy(rig, joint, "COPY_ROTATION", f"help_{joint}", TURNS.get(joint, ("", 1.0))[1])
