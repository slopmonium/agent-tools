"""Tells how well a planted weapon rests on the ground, by its real surface."""
import bpy
import numpy as np

from kit.moves.sheet import Sheet
from kit.rig import anatomy


def gap(rig, model, action):
    """How far the lowest point of the weapon is above the ground where that is worst, in metres, and
    in which frame. Below the ground it is negative. None if no weapon is planted."""
    sheet = Sheet(rig, action)
    weapon = np.flatnonzero(np.array(anatomy.owners(model)) == anatomy.ITEM)
    if not sheet.planted or not len(weapon):
        return None
    rig.animation_data.action = action
    return max(((_lowest(model, weapon, frame), frame) for frame in (sheet.first + row for row in sheet.planted)), key=lambda found: abs(found[0]))


def _lowest(model, vertices, frame):
    bpy.context.scene.frame_set(frame)
    shown = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = shown.to_mesh()
    places = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", places)
    shown.to_mesh_clear()
    up = np.array(shown.matrix_world)[2]
    return float((places.reshape(-1, 3)[vertices] @ up[:3] + up[3]).min())
