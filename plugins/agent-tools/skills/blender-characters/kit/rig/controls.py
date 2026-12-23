"""What an animator moves. Controls are bones that move no mesh: the joints of the body follow
them. Places for hands and feet bend the arms and legs, hips, chest and head turn on their
own, and the weapon takes the hands along. Fingers, toes and shoulders are turned directly. What the
left hand carries may have a control of its own, for when it leaves the hand."""
import bpy
import numpy as np

from kit.axes import to_blender
from kit.rig.armature import BODY, FRONT, LOOSE, UP, editing
from kit.body.standard import SIDES

BOTH = "both" ## on the left hand's control: 1 while it holds the right hand's weapon
FREE = "free" ## on the control of what the left hand carries: 1 while that is out of the hand
PAGES, SHUT = "pages", "shut" ## on the same: how many of its leaves are turned, and how far it is closed
ITEM = "ctl_item_l"
HOLDERS = {BOTH: "ctl_hand_l", FREE: ITEM, PAGES: ITEM, SHUT: ITEM} ## the bone each of these belongs to
ELBOW_OUT, KNEE_OUT = 0.45, 0.50 ## how far behind an elbow and before a knee their controls are
DIRECT = ("shoulder", "fingers", "tips", "thumb", "toes")
COLORS = {"": "THEME09", "l": "THEME04", "r": "THEME01"}


def add(rig, body, second, companion=None):
    """Adds the controls to the skeleton of a body, and what makes it follow them. [second] is how
    far below the first hand the other holds a weapon."""
    places = _places(body, second)
    if companion:
        grip = np.array(body.places()["grip_l"])
        places[ITEM] = ("ctl_body", grip, grip + (0, 0, -0.12), "box", 0.22)
    data = rig.data
    with editing(rig):
        for name, (parent, at, to, _shape, _size) in places.items():
            bone = data.edit_bones.new(name)
            bone.head, bone.tail = to_blender(at), to_blender(to)
            bone.parent = data.edit_bones[parent] if parent else None
            bone.use_deform = False
            bone.align_roll(UP if abs((bone.tail - bone.head).normalized().z) < 0.6 else FRONT)
    shapes = _shapes()
    for name, (_parent, _at, _to, shape, size) in places.items():
        _show(rig, name, shapes.get(shape), size)
    for side in "lr":
        for joint, shape, size in (("shoulder", "ring", 0.6), ("fingers", "ring", 1.6), ("tips", "ring", 1.4), ("thumb", "ring", 0.9), ("toes", "ring", 1.1)):
            _show(rig, f"{joint}_{side}", shapes[shape], size, relative=True)
    _sort(data, places)
    _follow(rig)
    if companion:
        _let_go(rig, data, companion)
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"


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
    _copy(rig, "hips", "COPY_TRANSFORMS", "ctl_hips")
    _copy(rig, "help_chest", "COPY_LOCATION", "hips").head_tail = 1.0
    _copy(rig, "waist", "COPY_ROTATION", "ctl_chest", 0.5)
    _copy(rig, "torso", "COPY_ROTATION", "ctl_chest")
    _copy(rig, "help_head", "COPY_LOCATION", "torso").head_tail = 1.0
    _copy(rig, "neck", "COPY_ROTATION", "ctl_head", 0.5)
    _copy(rig, "head", "COPY_ROTATION", "ctl_head")
    for side in "lr":
        _bend(rig, f"leg_{side}", f"shin_{side}", f"ctl_foot_{side}", f"ctl_knee_{side}")
        _copy(rig, f"foot_{side}", "COPY_ROTATION", f"ctl_foot_{side}")
        _bend(rig, f"arm_{side}", f"fore_{side}", f"help_wrist_{side}", f"ctl_elbow_{side}")
        # The cap of the shoulder points where the arm does, but does not roll with it. Plates on it
        # go along only a part of the way.
        _copy(rig, f"swing_{side}", "DAMPED_TRACK", f"fore_{side}").track_axis = "TRACK_Y"
        _copy(rig, f"pauldron_{side}", "DAMPED_TRACK", f"fore_{side}", 0.6).track_axis = "TRACK_Y"
        # The forearm rolls so that the palm can lie on the handle.
        roll = _copy(rig, f"roll_{side}", "LOCKED_TRACK", f"help_palm_{side}")
        roll.track_axis, roll.lock_axis = "TRACK_X", "LOCK_Y"
        _copy(rig, f"hand_{side}", "COPY_ROTATION", f"ctl_grip_{side}")
        _copy(rig, f"item_{side}", "COPY_ROTATION", f"ctl_hand_{side}")
    _property(rig, BOTH, "1: holds the weapon of the right hand too")
    _drive(rig, _copy(rig, "ctl_hand_l", "COPY_TRANSFORMS", "help_second"), BOTH)


def _let_go(rig, data, companion):
    """The item goes where its own control is, as far as it is free. Its halves and leaves are turned directly."""
    _property(rig, FREE, "1: out of the hand, where this control is")
    _property(rig, PAGES, "how many of its leaves are turned. Only a note, turn the leaves themselves")
    _property(rig, SHUT, "how far it is closed. Only a note, turn the halves themselves")
    _drive(rig, _copy(rig, "item_l", "COPY_TRANSFORMS", ITEM), FREE)
    for name in companion.turned(0, 0):
        next(each for each in data.collections if each.name.startswith("fingers")).assign(data.bones[name])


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


def _copy(rig, joint, kind, control, influence=1.0):
    follow = rig.pose.bones[joint].constraints.new(kind)
    follow.target, follow.subtarget, follow.influence = rig, control, influence
    return follow


def _bend(rig, upper, lower, end, toward):
    """Bends two joints so that the second ends at a control, and the middle points to another."""
    first, second, pole = (rig.data.bones[name] for name in (upper, lower, toward))
    reach = rig.pose.bones[lower].constraints.new("IK")
    reach.target, reach.subtarget, reach.pole_target, reach.pole_subtarget = rig, end, rig, toward
    reach.chain_count, reach.use_stretch, reach.iterations = 2, False, 200
    line = first.tail_local - first.head_local
    normal = (second.tail_local - first.head_local).cross(pole.head_local - first.head_local)
    aside, own = normal.cross(line), first.matrix_local.to_3x3().col[0]
    angle = own.angle(aside)
    # Blender counts this angle against the right-hand rule. The other sign folds limbs backwards.
    reach.pole_angle = -angle if own.cross(aside).dot(line) > 0 else angle


def _sort(data, places):
    controls, hands, helpers = (data.collections.new(title) for title in ("controls", "fingers, toes, shoulders", "helpers"))
    for name in places:
        (helpers if name.startswith("help") else controls).assign(data.bones[name])
    for joint in DIRECT:
        for side in "lr":
            hands.assign(data.bones[f"{joint}_{side}"])
    helpers.is_visible = data.collections[BODY].is_visible = data.collections[LOOSE].is_visible = False


def _show(rig, name, shape, size, relative=False):
    bone = rig.pose.bones[name]
    bone.custom_shape = shape
    bone.use_custom_shape_bone_size = relative
    bone.custom_shape_scale_xyz = (size,) * 3
    bone.color.palette = rig.data.bones[name].color.palette = COLORS[name[-1] if name[-2:] in ("_l", "_r") else ""]


def _shapes():
    """Lines that controls are drawn as. They are kept in a collection that is not shown."""
    turn = np.linspace(0, 2 * np.pi, 25)[:-1]
    ring = np.stack([np.cos(turn), 0 * turn, np.sin(turn)], axis=-1)
    square = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) * 0.5
    cube = [(x, y, z) for y in (-0.5, 0.5) for x, z in square]
    lines = {
        "ring": (ring, _loop(24)),
        "chest": (np.concatenate([ring + (0, 0.35, 0), ring * 0.8 + (0, 1.25, 0)]), _loop(24) + _loop(24, 24)),
        "crown": (ring + (0, 2.2, 0), _loop(24)),
        "floor": (np.concatenate([ring[:, [0, 2, 1]] * (1, 1, 0) + (0, 0, 0), [(0, 1.4, 0), (-0.15, 1.2, 0), (0.15, 1.2, 0)]]), _loop(24) + [(24, 25), (24, 26)]),
        "box": (np.array(cube), _loop(4) + _loop(4, 4) + [(i, i + 4) for i in range(4)]),
        "sole": (np.array([(x * 0.7, y, z) for x, y, z in cube]) + (0, 0.25, 0), _loop(4) + _loop(4, 4) + [(i, i + 4) for i in range(4)]),
        "dot": (np.concatenate([ring, ring[:, [1, 0, 2]], ring[:, [0, 2, 1]]]), _loop(24) + _loop(24, 24) + _loop(24, 48)),
    }
    shelf = bpy.data.collections.new("control shapes")
    result = {}
    for title, (points, edges) in lines.items():
        mesh = bpy.data.meshes.new(f"shape_{title}")
        mesh.from_pydata([tuple(point) for point in points], edges, [])
        result[title] = bpy.data.objects.new(f"shape_{title}", mesh)
        shelf.objects.link(result[title])
    shelf.use_fake_user = True
    return result


def _loop(count, first=0):
    return [(first + i, first + (i + 1) % count) for i in range(count)]
