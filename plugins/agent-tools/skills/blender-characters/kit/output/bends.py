"""Bends the left arm and leg as far as moves do, to see whether the body holds together there. The
other side is the same."""
import math

import bpy
from mathutils import Quaternion, Vector

from kit.output import pictures
from kit.output.camera import Camera
from kit.output.stance import stand
from kit.rig import record

VIEWS = (10, 60, 120, 180, 215)
AHEAD, OUT, TWIST = Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)) ## axes for the left side
## For each pose, how joints turn: (axis, degrees), one after another. The collarbone takes about a
## quarter of what an arm is raised by.
ARM = {
    "hanging": {}, "on the hip": {"shoulder": [(OUT, 12)], "arm": [(TWIST, 70), (AHEAD, -22), (OUT, 40)], "fore": [(AHEAD, 85)]},
    "raised to the side": {"shoulder": [(OUT, 22)], "arm": [(OUT, 68)]}, "overhead": {"shoulder": [(OUT, 36)], "arm": [(OUT, 109)]},
    "ahead": {"shoulder": [(TWIST, -14), (OUT, 8)], "arm": [(AHEAD, 88)], "fore": [(AHEAD, 30)]}, "behind": {"shoulder": [(TWIST, 8)], "arm": [(AHEAD, -45)], "fore": [(AHEAD, 25)]},
}
LEG = {
    "a step": {"leg": [(AHEAD, 35)], "shin": [(AHEAD, -30)]}, "raised": {"leg": [(AHEAD, 95)], "shin": [(AHEAD, -100)]},
    "to the side": {"leg": [(OUT, 40)]}, "behind": {"leg": [(AHEAD, -30)], "shin": [(AHEAD, -45)]},
}


def show(path, size=300):
    """A row for each pose. Without a weapon, as only the body matters."""
    rig = record.rig()
    rows, titles = [], []
    for limb, poses, joint, metres in (("arm", ARM, "arm_l", 0.66), ("leg", LEG, "shin_l", 1.16)):
        camera = Camera(size, size, metres, rig.data.bones[joint].head_local.z, outline=False)
        camera.light(True)
        for title, turns in poses.items():
            stand(camera.rig)
            _bend(camera.rig, turns)
            rows.append([camera.take(view) for view in VIEWS])
            titles.append(f"{limb} {title}")
    return pictures.sheet(rows, path, titles)


def _bend(rig, turns):
    for part, steps in turns.items():
        whole = Quaternion()
        for axis, degrees in steps:
            whole = Quaternion(axis, math.radians(degrees)) @ whole
        _turn(rig.pose.bones[f"{part}_l"], whole)
        if part == "arm": # it swings along, but does not twist
            along = whole @ Vector((0, 0, -1))
            swing = Vector((0, 0, -1)).rotation_difference(along)
            _turn(rig.pose.bones["swing_l"], swing)
            _turn(rig.pose.bones["pauldron_l"], Quaternion().slerp(swing, 0.6))
    bpy.context.view_layer.update()


def _turn(bone, turn):
    rest = bone.bone.matrix_local.to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = rest.inverted() @ turn @ rest
