"""Tells which parts of a figure go through each other in its moves. This looks at the real, bent surfaces in every frame, not at stand-ins. Cloth and hair do not
count, as they swing by themselves in a game. Hands may touch the weapon and each other."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from kit.rig import anatomy

PARTS = {"fingers": "hand", "tips": "hand", "thumb": "hand", "fore": "forearm", "roll": "forearm", "arm": "upper arm", "swing": "upper arm", "shoulder": "pauldron", "leg": "thigh", "foot": "shin", "toes": "shin", "item": "weapon", "neck": "head", "torso": "trunk", "waist": "trunk", "hips": "trunk"}


def look(rig, model, action):
    """Pairs of parts that touch, each with how many of its triangles do, by frame."""
    parts = _parts(rig, model)
    pairs = [pair for pair in _pairs() if pair[0] in parts and pair[1] in parts]
    rig.animation_data.action = action
    found = {}
    for frame in range(int(action.frame_range[0]), int(action.frame_range[1]) + 1):
        bpy.context.scene.frame_set(frame)
        shown = model.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = shown.to_mesh()
        places = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", places)
        shown.to_mesh_clear()
        places = [tuple(place) for place in places.reshape(-1, 3)]
        trees = {part: BVHTree.FromPolygons(places, faces, epsilon=0.0) for part, faces in parts.items()}
        for pair in pairs:
            touching = len(trees[pair[0]].overlap(trees[pair[1]]))
            if touching:
                found.setdefault(pair, {})[frame] = touching
    return found


def told(found):
    lines = [f"{a} and {b} in {_spans(frames)} (most in {max(frames, key=frames.get)}: {max(frames.values())})" for (a, b), frames in found.items()]
    return "; ".join(lines) or "clear"


def _parts(rig, model):
    """The faces of each part, by the bone that holds them most."""
    owner = anatomy.owners(model)
    hanging = {bone for bone in set(owner) if anatomy.hangs(rig, bone)}
    result = {}
    for face in model.data.polygons:
        bone = owner[face.vertices[0]]
        if bone not in hanging: # what a hand holds may have joints of its own, such as item_l_right
            first, side = (bone.split("_") + [""])[:2]
            result.setdefault(f"{PARTS.get(first, first)} {side}".strip(), []).append(tuple(face.vertices))
    return result


def _pairs():
    middle = ("trunk", "head")
    result = [("weapon r", part) for part in (*middle, *(f"{part} {side}" for part in ("upper arm", "forearm", "pauldron", "thigh", "shin") for side in "lr"))]
    result += [("weapon l", part) for part in (*middle, "forearm l", *(f"{part} {side}" for part in ("upper arm", "pauldron", "thigh", "shin") for side in "lr"), "forearm r", "hand r")]
    for own, other in (("l", "r"), ("r", "l")):
        for part in (f"forearm {own}", f"hand {own}"):
            result += [(part, thing) for thing in (*middle, f"upper arm {other}", f"pauldron {other}")]
    return result + [("forearm l", "forearm r"), ("hand l", "forearm r"), ("hand r", "forearm l")]


def _spans(frames):
    result = []
    for frame in sorted(frames):
        if result and frame == result[-1][1] + 1:
            result[-1][1] = frame
        else:
            result.append([frame, frame])
    return ", ".join(f"{first}-{last}" if last > first else str(first) for first, last in result)
