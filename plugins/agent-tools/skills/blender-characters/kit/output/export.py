"""Writes the figure in the open file as glTF: one skeleton, one mesh on it and an animation for
each move. A modelled face is a second mesh, with its expressions as morph targets, and what breaks off is one too. What a game has to know about moves goes along as "moves" in the extras of the skeleton's
node: "blows" in seconds, "stride" in metres, "loop", and "left_blows" if they land with the left hand."""
import math
import os

import bpy

from kit.moves.acts import BLOW
from kit.output import glb, joints
from kit.output.paints import painted
from kit.rig import record

MOVES = "moves"
## How far the figure has to turn from Blender's front to look along these.
FRONTS = {"+Z": 0.0, "-Z": math.pi}


def export(path, paint, front="+Z", names=None):
    """[front] is where the figure looks in the file: "+Z" as glTF wants it, "-Z" as Godot's
    nodes look. [names] are other names for joints, see joints.py."""
    rig = record.rig()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    was = rig.rotation_euler.z
    own = {name: rig[name] for name in rig.keys()} # what the file knows for itself is of no use to a game
    with painted(paint, record.model(rig), record.face(rig), record.shell(rig)) as copies:
        rig[MOVES] = _about_moves()
        for name in own:
            del rig[name]
        rig.rotation_euler.z = FRONTS[front]
        bpy.ops.object.select_all(action="DESELECT")
        rig.select_set(True)
        for copy in copies:
            copy.select_set(True)
        try:
            bpy.ops.export_scene.gltf(filepath=os.path.abspath(path), **_known({
                "export_format": "GLB", "use_selection": True, "export_yup": True, "export_def_bones": True, "export_extras": True,
                "export_animation_mode": "ACTIONS", "export_force_sampling": True, "export_optimize_animation_size": True, "export_anim_single_armature": True,
                "export_colors": True, "export_vertex_color": "ACTIVE", "export_morph": True, "export_morph_normal": False, "export_morph_animation": False, "export_cameras": False, "export_lights": False}))
        finally:
            rig.rotation_euler.z = was
            del rig[MOVES]
            for name, value in own.items():
                rig[name] = value
    if names:
        glb.rename(path, joints.checked(names))


def _known(options):
    """Those that this version of Blender has."""
    there = bpy.ops.export_scene.gltf.get_rna_type().properties
    return {name: value for name, value in options.items() if name in there}


def _about_moves():
    fps = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    result = {}
    for action in bpy.data.actions:
        about = {"loop": bool(action.get("loop", False))}
        blows = sorted(marker.frame / fps for marker in action.pose_markers if marker.name == BLOW)
        if blows:
            about["blows"] = blows
        if "stride" in action:
            about["stride"] = float(action["stride"])
        if "left_blows" in action:
            about["left_blows"] = True
        result[action.name] = about
    return result
