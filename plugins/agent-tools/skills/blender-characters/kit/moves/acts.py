"""Writes a move into the file as an action: curves for the controls, and what a game has to know
about it. How a body gets into its poses is up to others."""
import bpy
import numpy as np

from kit.moves import curves
from kit.rig import controls

PLACE, ANGLE = 0.006, 0.012 ## how far curves may be off: metres, and about two degrees
BLOW = "blow"


def written(title, channels, last, about):
    """[channels] are {(control, kind of value): a row for each frame}. [about] has "keys", "blows" and
    "loop", and maybe "stride", "planted" and "left_blows", see neutral.py. An action that exists is
    replaced."""
    action = _new(title)
    action.use_fake_user, action.id_root = True, "OBJECT"
    action["loop"] = about["loop"]
    if "stride" in about:
        action["stride"] = about["stride"]
    if "left_blows" in about:
        action["left_blows"] = True
    if "planted" in about:
        action["planted"] = [end for ends in about["planted"] for end in ends]
    for frame in about["blows"]:
        action.pose_markers.new(BLOW).frame = frame
    _draw(action, channels, about["keys"])
    action.use_frame_range, action.frame_start, action.frame_end = True, 0, last
    action.use_cyclic = about["loop"]
    return action


def _new(title):
    old = bpy.data.actions.get(title)
    if old:
        bpy.data.actions.remove(old)
    return bpy.data.actions.new(title)


def _draw(action, channels, keys):
    for (bone, kind), values in channels.items():
        values = np.array(values)
        if kind == "rotation_quaternion":
            for frame in range(1, len(values)): # both signs mean the same turn
                if np.dot(values[frame], values[frame - 1]) < 0:
                    values[frame] *= -1
        # Even what stays at rest gets a key, or it would keep what another action did.
        still = np.abs(values - values[0]).max() < 1e-4
        chosen = [0] if still else curves.fit(values, keys, ANGLE if kind == "rotation_quaternion" else PLACE)
        curves.write(action, controls.path(bone, kind), bone, values, chosen)
