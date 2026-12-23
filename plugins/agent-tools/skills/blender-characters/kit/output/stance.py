"""Lets the figure stand as it was modelled, or with arms and legs spread as reference pictures
often show them."""
import math

from mathutils import Matrix, Quaternion, Vector

from kit.rig.anatomy import ITEM

AHEAD = Vector((0, -1, 0)) ## in Blender, where the figure looks


def stand(rig, arms=0.0, legs=0.0, weapon=False):
    """[arms] and [legs] are degrees outward. Moves and controls are put aside until the file is
    opened again."""
    if rig.animation_data:
        rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix()
        for constraint in bone.constraints:
            constraint.mute = True
    for sign, side in ((1, "l"), (-1, "r")):
        _turn(rig.pose.bones[f"arm_{side}"], -sign * arms)
        _turn(rig.pose.bones[f"leg_{side}"], -sign * legs)
    if not weapon:
        rig.pose.bones[ITEM].scale = (0, 0, 0)


def _turn(bone, degrees):
    """About the line through the figure from back to front."""
    axis = bone.bone.matrix_local.to_3x3().inverted() @ AHEAD
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = Quaternion(axis, math.radians(degrees))


def height(rig):
    return rig.data.bones["head"].tail_local.z
