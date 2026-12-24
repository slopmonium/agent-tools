"""Puts controls into a skeleton: bones that move no mesh and are drawn as lines, and the rules by
which joints follow them. What controls there are is up to controls.py for people, and paws.py for
what walks on four legs."""
import bpy
import numpy as np

from kit.axes import to_blender
from kit.rig.armature import BODY, FRONT, LOOSE, UP, editing

COLORS = {"": "THEME09", "l": "THEME04", "r": "THEME01"}


def build(rig, places, direct, title):
    """[places] are {name: (parent, place, where it points to, the shape it is shown as, how large)}.
    [direct] are joints that are turned themselves, as (name, shape, size), kept under [title]."""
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
    for name, shape, size in direct:
        _show(rig, name, shapes[shape], size, relative=True)
    _sort(data, places, [name for name, _shape, _size in direct], title)
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"


def copy(rig, joint, kind, control, influence=1.0):
    follow = rig.pose.bones[joint].constraints.new(kind)
    follow.target, follow.subtarget, follow.influence = rig, control, influence
    return follow


def bend(rig, upper, lower, end, toward):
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


def _sort(data, places, direct, title):
    controls, turned, helpers = (data.collections.new(each) for each in ("controls", title, "helpers"))
    for name in places:
        (helpers if name.startswith("help") else controls).assign(data.bones[name])
    for name in direct:
        turned.assign(data.bones[name])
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
