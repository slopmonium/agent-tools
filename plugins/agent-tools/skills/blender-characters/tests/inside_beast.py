"""Run inside Blender: something on four legs stands as it was made, and its paws go where their
controls do."""
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, sys.argv[-1])
from kit.body.beast import Beast
from kit.rig import armature, paws, record

beast = Beast()
mesh = bpy.data.meshes.new("nothing")
model = bpy.data.objects.new("Model", mesh)
bpy.context.scene.collection.objects.link(model)
rig = armature.build("Rig", beast.skeleton([]), model)
record.write(rig, beast, None, None, False, None)
paws.add(rig, beast)
body = [bone.name for bone in rig.data.bones if not bone.name.startswith(("ctl_", "help_"))]


def ends(name):
    bone = rig.pose.bones[name]
    return np.array([*bone.head, *bone.tail])


def moved(control, by):
    bone = rig.pose.bones[control]
    bone.location = bone.bone.matrix_local.to_3x3().inverted() @ Vector(by)
    bpy.context.view_layer.update()


bpy.context.view_layer.update()
for name in body:
    bone = rig.data.bones[name]
    apart = np.abs(ends(name) - [*bone.head_local, *bone.tail_local]).max()
    assert apart < 1e-3, f"{name} moves by {apart} without anybody touching a control"

planted = {name: ends(name) for name in ("hand_l", "hand_r", "foot_l", "foot_r")}
bends = {name: ends(name)[1] for name in ("fore_l", "shin_l")}
moved("ctl_body", (0, 0, -0.12))
for name, was in planted.items():
    assert np.abs(ends(name) - was).max() < 2e-3, f"{name} slides when the body sinks"
# In Blender the figure looks along -Y.
assert ends("fore_l")[1] > bends["fore_l"], "elbows bend backward"
assert ends("shin_l")[1] < bends["shin_l"], "knees bend forward"
moved("ctl_hand_r", (0, -0.05, 0.10))
assert np.abs(ends("hand_r") - planted["hand_r"] - np.tile((0, -0.05, 0.10), 2)).max() < 2e-3, "a paw follows its control"
assert isinstance(record.body(rig), Beast), "the file remembers what kind of body it is"
