"""Reads moves back from the controls of a Blender file, to give them to others or to begin new
moves from a pose."""
import bpy
from mathutils import Matrix, Vector

from kit.axes import BACK, TURN
from kit.body import standard
from kit.moves import fingers, shoulders
from kit.moves.carry import BLOW
from kit.moves.neutral import FREE, HOLD, LAID, PAGES, SHRUG, SHUT, listed, placed
from kit.rig import controls, record
from kit.rig.controls import BOTH

SAME = 0.05 ## a hand that is turned this much like its control, in radians, was laid that way
## Neutral name: the bone that says how it is turned, and where it is measured from at rest.
CARRIERS = {"root": ("ctl_body", "middle"), "hips": ("hips", "hips"), "chest": ("torso", "torso"), "head": ("head", "head")}
CARRIERS |= {f"{part}_{side}": (f"ctl_{part}_{side}", f"{place}_{side}") for part, place in (("hand", "grip"), ("foot", "foot")) for side in "lr"}


def move(rig, action):
    """In the neutral format, at the file's own frame rate."""
    scene, was = bpy.context.scene, rig.animation_data.action
    rig.animation_data.action = action
    first, last = (int(end) for end in action.frame_range)
    at = {name: Vector(place) for name, place in record.body(rig).places().items()} | {"middle": Vector((0, record.body(rig).middle, 0))}
    frames = []
    for number in range(first, last + 1):
        scene.frame_set(number)
        frames.append(_frame(rig, at))
    rig.animation_data.action = was
    loop = bool(action.get("loop", False))
    if loop and all(max(abs(a - b) for a, b in zip(frames[0][name], frame[name])) < 1e-5 for frame in frames for name in CARRIERS):
        frames = frames[:1]
    keys = {round(point.co.x) - first for curve in action.fcurves for point in curve.keyframe_points if curve.data_path.startswith('pose.bones["ctl_hips"]')}
    result = {"frames": frames, "keys": sorted(key for key in keys if 0 <= key < len(frames)) or [0], "blows": sorted(marker.frame - first for marker in action.pose_markers if marker.name == BLOW), "loop": loop}
    if "planted" in action:
        ends = [min(int(end) - first, len(frames) - 1) for end in action["planted"]] # one frame may stand for all
        result["planted"] = [list(pair) for pair in zip(ends[::2], ends[1::2])]
    return result | ({"stride": float(action["stride"])} if "stride" in action else {}) | ({"left_blows": True} if "left_blows" in action else {})


def pose(rig, title="ready"):
    """The first frame of a move."""
    return move(rig, bpy.data.actions[title])["frames"][0]


def _turned(rig, bone):
    """How a bone is turned from its rest."""
    return (rig.pose.bones[bone].matrix @ rig.data.bones[bone].matrix_local.inverted()).to_quaternion()


def _item(rig, control, origin):
    return listed(BACK @ control.matrix @ rig.data.bones[controls.ITEM].matrix_local.inverted() @ TURN @ Matrix.Translation(origin))


def _shrug(rig, frame, at, sign, side):
    """What a shoulder does beyond going along with its arm, in degrees up and ahead."""
    bone = rig.pose.bones[f"shoulder_{side}"]
    rest = (TURN.to_3x3().inverted() @ bone.bone.matrix_local.to_3x3()).to_quaternion()
    chest, hand, elbow = placed(frame["chest"]), Vector(frame[f"hand_{side}"][:3]), Vector(frame[f"elbow_{side}"][:3])
    shoulder, upright = chest @ (at[f"arm_{side}"] - at["torso"]), chest.to_3x3().inverted()
    along = shoulders.along(upright @ (hand - shoulder), upright @ (elbow - shoulder).normalized())
    return [whole - part for whole, part in zip(shoulders.told(rest @ bone.rotation_quaternion @ rest.inverted(), sign), along)]


def _frame(rig, at):
    result = {}
    for name, (bone, origin) in CARRIERS.items():
        result[name] = listed(BACK @ rig.pose.bones[bone].matrix @ rig.data.bones[bone].matrix_local.inverted() @ TURN @ Matrix.Translation(at[origin]))
    for name, bone in (("elbow", "fore"), ("knee", "shin")):
        for _sign, side in standard.SIDES:
            result[f"{name}_{side}"] = [*(BACK @ rig.pose.bones[f"{bone}_{side}"].head), 0.0, 0.0, 0.0, 1.0]
    result[HOLD] = float(rig.pose.bones["ctl_hand_l"][BOTH])
    for sign, side in standard.SIDES:
        result[f"curl_{side}"] = fingers.curl(rig, sign, side)
        result[LAID[side]] = float(_turned(rig, f"ctl_grip_{side}").rotation_difference(_turned(rig, f"ctl_hand_{side}")).angle < SAME)
        result |= zip(SHRUG[side], _shrug(rig, result, at, sign, side))
    item = rig.pose.bones.get(controls.ITEM)
    for name, noted in ((FREE, controls.FREE), (PAGES, controls.PAGES), (SHUT, controls.SHUT)):
        result[name] = float(item[noted]) if item else 0.0
    result["item_l"] = _item(rig, item, at["grip_l"]) if item and result[FREE] > 0 else result["hand_l"]
    return result
