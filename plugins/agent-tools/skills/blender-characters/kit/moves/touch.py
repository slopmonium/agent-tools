"""Tells which parts of a figure go through each other in its moves. This looks at the real, bent surfaces in every frame, not at stand-ins. Cloth and hair do not
count, as they swing by themselves in a game. Hands may touch the weapon and each other."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from kit.moves import spans
from kit.rig import anatomy, record

PARTS = {"fingers": "hand", "tips": "hand", "thumb": "hand", "fore": "forearm", "roll": "forearm", "arm": "upper arm", "swing": "upper arm", "shoulder": "pauldron", "leg": "thigh", "foot": "shin", "toes": "shin", "item": "weapon", "neck": "head", "torso": "trunk", "waist": "trunk", "hips": "trunk"}


def look(rig, models, action):
    """Pairs of parts that touch, each with how many of its triangles do, by frame. [models] are the body
    and what else hangs on the skeleton."""
    parts = _parts(rig, models)
    pairs = [pair for pair in _pairs(record.strapped(rig)) if pair[0] in parts and pair[1] in parts]
    rig.animation_data.action = action
    found = {}
    for frame in range(int(action.frame_range[0]), int(action.frame_range[1]) + 1):
        bpy.context.scene.frame_set(frame)
        places = [tuple(place) for model in models for place in _places(model)]
        trees = {part: BVHTree.FromPolygons(places, faces, epsilon=0.0) for part, faces in parts.items()}
        for pair in pairs:
            touching = len(trees[pair[0]].overlap(trees[pair[1]]))
            if touching:
                found.setdefault(pair, {})[frame] = touching
    return found


def told(found):
    lines = [f"{a} and {b} in {spans.told(frames)} (most in {max(frames, key=frames.get)}: {max(frames.values())})" for (a, b), frames in found.items()]
    return "; ".join(lines) or "clear"


def _places(model):
    """Where its points are in this frame."""
    shown = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = shown.to_mesh()
    places = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", places)
    shown.to_mesh_clear()
    return places.reshape(-1, 3)


def _parts(rig, models):
    """The faces of each part, by the bone that holds them most."""
    result, before = {}, 0
    for model in models:
        owner = anatomy.owners(model)
        hanging = {bone for bone in set(owner) if anatomy.hangs(rig, bone)}
        for face in model.data.polygons:
            bone = owner[face.vertices[0]]
            if bone not in hanging: # what a hand holds may have joints of its own, such as item_l_right
                first, side = (bone.split("_") + [""])[:2]
                result.setdefault(f"{PARTS.get(first, first)} {side}".strip(), []).append(tuple(before + corner for corner in face.vertices))
        before += len(owner)
    return result


def _pairs(strapped):
    middle = ("trunk", "head")
    result = [("weapon r", part) for part in (*middle, *(f"{part} {side}" for part in ("upper arm", "forearm", "pauldron", "thigh", "shin") for side in "lr"))]
    result += [("weapon l", part) for part in (*middle, *(() if strapped else ("forearm l",)), *(f"{part} {side}" for part in ("upper arm", "pauldron", "thigh", "shin") for side in "lr"), "forearm r", "hand r", "weapon r")]
    for own, other in (("l", "r"), ("r", "l")):
        for part in (f"forearm {own}", f"hand {own}"):
            result += [(part, thing) for thing in (*middle, f"upper arm {other}", f"pauldron {other}")]
    return result + [("forearm l", "forearm r"), ("hand l", "forearm r"), ("hand r", "forearm l")]
