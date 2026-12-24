"""What an animator moves. Controls are bones that move no mesh: the joints of the body follow
them. Places for hands and feet bend the arms and legs, hips, chest and head turn on their
own, and the weapon takes the hands along. Fingers, toes and shoulders are turned directly. What the
left hand carries may have a control of its own, for when it leaves the hand."""
import numpy as np

from kit.body.standard import SIDES
from kit.rig import making

BOTH = "both" ## on the left hand's control: 1 while it holds the right hand's weapon
FREE = "free" ## on the control of what the left hand carries: 1 while that is out of the hand
PAGES, SHUT = "pages", "shut" ## on the same: how many of its leaves are turned, and how far it is closed
ITEM = "ctl_item_l"
HOLDERS = {BOTH: "ctl_hand_l", FREE: ITEM, PAGES: ITEM, SHUT: ITEM} ## the bone each of these belongs to
ELBOW_OUT, KNEE_OUT = 0.45, 0.50 ## how far behind an elbow and before a knee their controls are
## Joints that are turned directly, and how each is shown.
DIRECT = (("shoulder", "ring", 0.6), ("fingers", "ring", 1.6), ("tips", "ring", 1.4), ("thumb", "ring", 0.9), ("toes", "ring", 1.1))
TURNED = "fingers, toes, shoulders"


def add(rig, body, second, companion=None):
    """Adds the controls to the skeleton of a body, and what makes it follow them. [second] is how
    far below the first hand the other holds a weapon."""
    places = _places(body, second)
    if companion:
        grip = np.array(body.places()["grip_l"])
        places[ITEM] = ("ctl_body", grip, grip + (0, 0, -0.12), "box", 0.22)
    making.build(rig, places, [(f"{joint}_{side}", shape, size) for side in "lr" for joint, shape, size in DIRECT], TURNED)
    _follow(rig)
    if companion:
        _let_go(rig, companion)


def _places(body, second):
    """Name: parent, place, where it points to, the shape it is shown as and how large."""
    at = {name: np.array(place) for name, place in body.places().items()}
    joints = body.skeleton([])
    waist, neck = np.array(joints["waist"].at), np.array(joints["neck"].at)
    middle, palm = np.array((0, body.middle, 0)), body.arm[2]
    places = {
        "ctl_root": ("", (0, 0, 0), (0, 0, -0.30), "floor", 0.55),
        "ctl_body": ("ctl_root", middle, middle + (0, 0.15, 0), "ring", 0.42),
        "ctl_hips": ("ctl_body", at["hips"], waist, "ring", 0.26),
        "help_chest": ("ctl_body", waist, joints["torso"].at, "", 0),
        "ctl_chest": ("help_chest", waist, waist + (0, 0.20, 0), "chest", 0.24),
        "help_head": ("ctl_body", neck, joints["head"].at, "", 0),
        "ctl_head": ("help_head", neck, neck + (0, 0.20, 0), "crown", 0.18),
    }
    for _side, name in SIDES:
        fore, grip, shin, foot = (at[f"{part}_{name}"] for part in ("fore", "grip", "shin", "foot"))
        wrist = grip + (0, palm, 0)
        places |= {
            f"ctl_hand_{name}": ("ctl_body", grip, grip + (0, 0, -0.12), "box", 0.09),
            f"ctl_grip_{name}": (f"ctl_hand_{name}", grip, grip + (0, -0.06, 0), "ring", 0.10),
            f"help_wrist_{name}": (f"ctl_grip_{name}", wrist, grip, "", 0),
            f"help_palm_{name}": (f"ctl_grip_{name}", wrist + (0.25, 0, 0), wrist + (0.25, -0.03, 0), "", 0),
            f"ctl_elbow_{name}": ("ctl_chest", fore + (0, 0, ELBOW_OUT), fore + (0, 0, ELBOW_OUT + 0.07), "dot", 0.035),
            f"ctl_foot_{name}": ("ctl_body", foot, joints[f"toes_{name}"].at, "sole", 0.13),
            f"ctl_knee_{name}": ("ctl_body", shin + (0, 0, -KNEE_OUT), shin + (0, 0, -KNEE_OUT - 0.07), "dot", 0.035),
        }
    lower = at["grip_r"] + (0, 0, second)
    places["help_second"] = ("ctl_hand_r", lower, lower + (0, 0, -0.12), "", 0)
    return places


def _follow(rig):
    making.copy(rig, "hips", "COPY_TRANSFORMS", "ctl_hips")
    making.copy(rig, "help_chest", "COPY_LOCATION", "hips").head_tail = 1.0
    making.copy(rig, "waist", "COPY_ROTATION", "ctl_chest", 0.5)
    making.copy(rig, "torso", "COPY_ROTATION", "ctl_chest")
    making.copy(rig, "help_head", "COPY_LOCATION", "torso").head_tail = 1.0
    making.copy(rig, "neck", "COPY_ROTATION", "ctl_head", 0.5)
    making.copy(rig, "head", "COPY_ROTATION", "ctl_head")
    for side in "lr":
        making.bend(rig, f"leg_{side}", f"shin_{side}", f"ctl_foot_{side}", f"ctl_knee_{side}")
        making.copy(rig, f"foot_{side}", "COPY_ROTATION", f"ctl_foot_{side}")
        making.bend(rig, f"arm_{side}", f"fore_{side}", f"help_wrist_{side}", f"ctl_elbow_{side}")
        # The cap of the shoulder points where the arm does, but does not roll with it. Plates on it
        # go along only a part of the way.
        making.copy(rig, f"swing_{side}", "DAMPED_TRACK", f"fore_{side}").track_axis = "TRACK_Y"
        making.copy(rig, f"pauldron_{side}", "DAMPED_TRACK", f"fore_{side}", 0.6).track_axis = "TRACK_Y"
        # The forearm rolls so that the palm can lie on the handle.
        roll = making.copy(rig, f"roll_{side}", "LOCKED_TRACK", f"help_palm_{side}")
        roll.track_axis, roll.lock_axis = "TRACK_X", "LOCK_Y"
        making.copy(rig, f"hand_{side}", "COPY_ROTATION", f"ctl_grip_{side}")
        making.copy(rig, f"item_{side}", "COPY_ROTATION", f"ctl_hand_{side}")
    _property(rig, BOTH, "1: holds the weapon of the right hand too")
    _drive(rig, making.copy(rig, "ctl_hand_l", "COPY_TRANSFORMS", "help_second"), BOTH)


def _let_go(rig, companion):
    """The item goes where its own control is, as far as it is free. Its halves and leaves are turned directly."""
    _property(rig, FREE, "1: out of the hand, where this control is")
    _property(rig, PAGES, "how many of its leaves are turned. Only a note, turn the leaves themselves")
    _property(rig, SHUT, "how far it is closed. Only a note, turn the halves themselves")
    _drive(rig, making.copy(rig, "item_l", "COPY_TRANSFORMS", ITEM), FREE)
    for name in companion.turned(0, 0):
        rig.data.collections[TURNED].assign(rig.data.bones[name])


def _property(rig, name, description):
    """A number from 0 to 1 that can be animated."""
    bone = rig.pose.bones[HOLDERS[name]]
    bone[name] = 0.0
    bone.id_properties_ui(name).update(min=0.0, max=1.0, description=description)
    bone.property_overridable_library_set(f'["{name}"]', True)


def _drive(rig, constraint, name):
    """Lets such a number say how much a constraint counts."""
    driver = constraint.driver_add("influence").driver
    driver.type = "AVERAGE"
    source = driver.variables.new()
    source.targets[0].id = rig
    source.targets[0].data_path = path(HOLDERS[name], name)


def path(bone, kind):
    """Where Blender finds a value of a control."""
    return f'pose.bones["{bone}"]' + (f'["{kind}"]' if kind in HOLDERS else f".{kind}")
