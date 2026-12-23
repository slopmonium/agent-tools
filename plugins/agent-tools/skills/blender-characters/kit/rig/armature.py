"""Makes the joints of a figure in Blender and lets them move its model."""
import bpy
from mathutils import Vector

from kit.axes import to_blender

FRONT, UP = Vector((0, -1, 0)), Vector((0, 0, 1))


BODY, LOOSE = "body", "loose"


def build(title, joints, model):
    """One bone for each joint, sorted into those of the body and those of hanging things. The
    model's vertex groups have the same names."""
    data = bpy.data.armatures.new(title)
    rig = bpy.data.objects.new(title, data)
    bpy.context.scene.collection.objects.link(rig)
    with editing(rig):
        for name, joint in joints.items():
            bone = data.edit_bones.new(name)
            bone.head, bone.tail = to_blender(joint.at), to_blender(joint.to)
            if joint.parent:
                bone.parent = data.edit_bones[joint.parent]
                bone.use_connect = (bone.head - bone.parent.tail).length < 1e-4
            # Every joint bends about its own X axis.
            bone.align_roll(UP if abs((bone.tail - bone.head).normalized().z) < 0.6 else FRONT)
    body, loose = data.collections.new(BODY), data.collections.new(LOOSE)
    for name in joints:
        (loose if name[-1].isdigit() else body).assign(data.bones[name])
    data.display_type = "STICK"
    hang(model, rig)
    return rig


def hang(model, rig):
    """Lets a mesh follow the joints that its vertex groups are named after."""
    model.parent = rig
    follow = model.modifiers.new("Armature", "ARMATURE")
    follow.object = rig


class editing:
    """While this lasts, the bones of a rig can be changed."""

    def __init__(self, rig):
        self.rig = rig

    def __enter__(self):
        bpy.ops.object.select_all(action="DESELECT")
        self.rig.select_set(True)
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")

    def __exit__(self, *_error):
        bpy.ops.object.mode_set(mode="OBJECT")
