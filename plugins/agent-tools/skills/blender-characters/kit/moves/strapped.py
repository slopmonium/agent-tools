"""Keeps what is strapped to the left forearm, such as a shield, along that forearm.

A hand can turn a book any way it likes, but not a shield: its straps hold the arm too. So its face
looks where the elbow lets it. Key poses only have to say where the hand is, where the elbow points
and which way the top looks (`left_aim`). Everything that moves the arm comes before this."""
import numpy as np
from mathutils import Matrix, Vector

from kit.axes import to_blender
from kit.moves.sheet import Sheet, at_rest, placed

ROUNDS = 4 ## the wrist moves when the hand turns, and the elbow with it
TOP, ALONG = Vector(to_blender((0, 0, -1))), Vector(to_blender((0, 1, 0))) ## of the shield, on an arm that hangs


def follow(rig, action):
    """Gives how far it was turned away from the forearm at worst, in degrees."""
    sheet, worst = Sheet(rig, action), 0.0
    with at_rest(rig):
        sheet.values("ctl_grip_l", "rotation_quaternion")[:] = (1, 0, 0, 0)
        for row in range(len(sheet)):
            sheet.show(row)
            for number in range(ROUNDS):
                off = _turn(rig, sheet, row)
                worst = max(worst, off) if number == 0 else worst
    for bone in ("ctl_hand_l", "ctl_grip_l"):
        sheet.write(bone, "rotation_quaternion")
    return worst


def _turn(rig, sheet, row):
    hand, elbow = (Matrix(place) for place in placed(rig, ("ctl_hand_l", "fore_l")))
    rest = rig.data.bones["ctl_hand_l"].matrix_local.to_3x3()
    was = hand.to_3x3() @ rest.inverted()
    along = (elbow.translation - hand.translation).normalized()
    top = was @ TOP
    top = (top - along * top.dot(along)).normalized()
    # What takes the shield of a hanging arm there: its own directions, and then those it should have.
    turn = _frame(top, along) @ _frame(TOP, ALONG).transposed()
    bone = rig.pose.bones["ctl_hand_l"]
    bone.matrix = Matrix.Translation(hand.translation) @ (turn @ rest).to_4x4()
    sheet.values("ctl_hand_l", "rotation_quaternion")[row] = np.array(bone.rotation_quaternion)
    return float(np.degrees((was @ ALONG).angle(along)))


def _frame(top, along):
    return Matrix((top.cross(along), top, along)).transposed()
