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
was = {name: ends(name) for name in ("torso", "neck", "head")}
moved("ctl_head", (0, 0.05, 0))
assert np.abs(ends("torso") - was["torso"]).max() < 1e-3, "the trunk stays when the neck slides into it"
assert all(np.abs(ends(name) - was[name] - np.tile((0, 0.05, 0), 2)).max() < 2e-3 for name in ("neck", "head")), "and the head goes along"
assert isinstance(record.body(rig), Beast), "the file remembers what kind of body it is"

# Moves: paws stay where they are told, and what was written can be read again.
from kit.commands import beasts
from kit.moves import footing
from kit.moves.pace import WALK, Pace, joined, rounds
from kit.moves.poses import HIT, REST, Keyed


class Told:
    def __init__(self):
        self.rig, self.model, self.said = rig, model, []

    def say(self, words):
        self.said.append(words)


for bone in rig.pose.bones:
    bone.location, bone.rotation_quaternion = (0, 0, 0), (1, 0, 0, 0)
mesh.from_pydata([(0, 0, 0.5)], [], []) # which is never below the floor
low = (0.0, -0.04, 0.0)
walk = Pace(stride=0.5, last=24, lands=WALK).keyed({"body": [(0, low)]})
moves = {
    "ready": Keyed(48, loop=True, keys={"body": [(0, low)], "head": [(0, (5, 0, 0))]}),
    "walk": walk,
    "bite": Keyed(30, blows=[12], keys={"body": [(0, REST), (12, (0, -0.05, -0.08), HIT), (30, REST)], "head": [(0, REST), (12, (20, 0, 0), HIT), (30, REST)]}),
}
job = Told()
beasts.pose(job, moves, ["ready", "walk", "bite"])
assert all("every paw holds its place" in words for words in job.said), job.said


def shown(title, frame):
    rig.animation_data.action = bpy.data.actions[title]
    bpy.context.scene.frame_set(frame)


shown("ready", 0)
stands, chest = {name: ends(name) for name in planted}, ends("torso")
for frame in range(0, 31, 3):
    shown("bite", frame)
    for name, was in stands.items():
        assert np.abs(ends(name) - was).max() < 4e-3, f"{name} slides in a bite"
assert np.abs(ends("torso") - chest).max() < 4e-3, "a move that ends with REST ends ready"
pace = Pace(stride=0.5, last=24, lands=WALK)
assert min(sum(pace.on_the_ground(paw, frame) for paw in WALK) for frame in range(24)) >= 2, "a walk always has two paws down"
for name in planted:
    for frame in range(24):
        heel_down = (frame / 24 - WALK[name]) % 1.0 < pace.stance * 0.5
        if heel_down and pace.on_the_ground(name, frame + 1):
            shown("walk", frame)
            before = rig.pose.bones[f"ctl_{name}"].matrix.translation.copy()
            shown("walk", frame + 1)
            way = rig.pose.bones[f"ctl_{name}"].matrix.translation - before
            assert abs(way.y - 0.5 / 24) < 6e-3 and abs(way.z) < 6e-3, f"{name} slides in a walk: {way}"
assert bpy.data.actions["walk"]["stride"] == 0.5 and [marker.frame for marker in bpy.data.actions["bite"].pose_markers] == [12]
beasts.pose(job, {"far": Keyed(10, keys={"body": [(0, (0, 0.4, 0))]})}, ["far"])
assert "short of its place" in job.said[-1], "it tells when legs are too short"

charge = joined({"body": [(0, (0, 0, 0)), (9, (0, -0.02, 0))]}, rounds(Keyed(4, keys={"body": [(0, (0, 0.01, 0)), (2, (0, 0.03, 0))]}, loop=True), 10, 2), {"body": [(20, (0, 0, 0))]})
assert [key[0] for key in charge["body"]] == [0, 9, 10, 12, 14, 16, 20], "a pace goes round inside a longer move"
