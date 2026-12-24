"""Looks how the paws of a beast hold the ground: whether legs are long enough for where their
controls are, and whether anything goes through the floor. It only looks."""
import bpy
import numpy as np

from kit.moves.prowling import PAWS

FAR, DEEP = 0.015, 0.015 ## metres that nobody sees


def look(rig, model, action):
    """How far each paw is away from its control and how deep the figure is in the floor where that is
    worst, as {"hand_r": (metres, frame), "floor": (metres, frame)}. What cannot be seen is left out."""
    was, rig.animation_data.action = rig.animation_data.action, action
    worst = {}
    first, last = (int(end) for end in action.frame_range)
    for frame in range(first, last + 1):
        bpy.context.scene.frame_set(frame)
        for paw in PAWS:
            asked, there = rig.pose.bones[f"help_{paw[:-2]}_heel_{paw[-1]}"].matrix, rig.pose.bones[paw].matrix
            _note(worst, paw, (asked.translation - there.translation).length, FAR, frame)
        _note(worst, "floor", -_lowest(model), DEEP, frame)
    rig.animation_data.action = was
    return worst


def told(worst):
    said = [f"{part} is {metres * 100:.0f} cm short of its place in {frame}" for part, (metres, frame) in worst.items() if part != "floor"]
    if "floor" in worst:
        said.append("something is {:.0f} cm below the floor in {}".format(worst["floor"][0] * 100, worst["floor"][1]))
    return "; ".join(said) or "every paw holds its place"


def _note(worst, name, metres, seen, frame):
    if metres > max(seen, worst.get(name, (0.0, 0))[0]):
        worst[name] = metres, frame


def _lowest(model):
    shown = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = shown.to_mesh()
    places = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", places)
    shown.to_mesh_clear()
    up = np.array(shown.matrix_world)[2]
    return float((places.reshape(-1, 3) @ up[:3] + up[3]).min())
