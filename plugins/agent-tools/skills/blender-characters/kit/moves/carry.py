"""Turns neutral moves into actions for the controls, one for each move.

Blows become pose markers named "blow". The ground covered by a walk or run cycle is kept in
the action's property "stride", in metres, and "loop" says whether it repeats. "planted" has the
first and last frame of each time in which the weapon rests on the ground."""
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from kit.axes import BACK, TURN
from kit.body import standard
from kit.body.companion import AXIS
from kit.body.weapon import Weapon
from kit.moves import blade, curves, elbows, fingers
from kit.moves.neutral import FREE, HOLD, LAID, PAGES, SHUT, between, blend, listed, placed, places
from kit.rig import controls, record
from kit.rig.controls import BOTH, ELBOW_OUT, KNEE_OUT

PLACE, ANGLE = 0.006, 0.012 ## how far curves may be off: metres, and about two degrees
BLOW = "blow"
AHEAD, UP = Vector((0, 0, -1)), Vector((0, 1, 0))
WRIST_IN, WRIST_OUT, ROLL = np.radians(24), np.radians(34), np.radians(85)


def carry(rig, moves, follow_ups=None, clear=True):
    """The moves have to fit the body, see fit.py. If [clear], arms and weapon are led around each
    other and the body, except where the weapon is planted at some time: this would lift it, and
    untangle.py does not. A follow-up is a move that only comes after another, by name: that one and
    the frame it is cut at. It then starts from there, instead of from the ready pose. An action
    that exists is replaced."""
    body, weapon = record.body(rig), record.weapon(rig)
    for title, (before, frame) in (follow_ups or {}).items():
        if title in moves and before in moves:
            _begin_from(moves[title], moves[before]["frames"][frame])
    rig.animation_data_create()
    for title, move in moves.items():
        action = _action(title)
        action.use_fake_user, action.id_root = True, "OBJECT"
        action["loop"] = move["loop"]
        if "stride" in move:
            action["stride"] = move["stride"]
        if "left_blows" in move:
            action["left_blows"] = True
        if "planted" in move:
            action["planted"] = [end for ends in move["planted"] for end in ends]
        for frame in move["blows"]:
            action.pose_markers.new(BLOW).frame = frame
        frames = move["frames"] if len(move["frames"]) > 1 else move["frames"] * 2
        clearing = clear and len(frames) > 2 and not move.get("planted")
        if clearing and weapon:
            _lead_weapon_around(frames, body, weapon, move["loop"])
        _write(action, _channels(rig, body, weapon, frames, clearing, move["loop"]), move["keys"])
        action.use_frame_range, action.frame_start, action.frame_end = True, 0, len(frames) - 1
        action.use_cyclic = move["loop"]


def _action(title):
    old = bpy.data.actions.get(title)
    if old:
        bpy.data.actions.remove(old)
    return bpy.data.actions.new(title)


def _write(action, channels, keys):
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


def _channels(rig, body, weapon, frames, clearing, loops):
    """What each control does in each frame, compared with where its parent takes it."""
    at = {name: Vector(place) for name, place in body.places().items()}
    joints = body.skeleton([])
    waist, neck, middle = Vector(joints["waist"].at), Vector(joints["neck"].at), Vector((0, body.middle, 0))
    result, reader = {}, {side: _Hand(sign) for sign, side in standard.SIDES}
    last_free, second_hand = None, Vector((0, 0, (weapon or Weapon()).second))
    arms, companion = _arms(body, weapon, frames, clearing, loops), record.companion(rig)
    for index, frame in enumerate(frames):
        place = places(frame)
        for _sign, side in standard.SIDES:
            place[f"hand_{side}"].translation += arms[index]["shift"]
        both = frame[HOLD]
        pose = _Pose(rig, result)
        pose.keep("ctl_root", Matrix())
        pose.put("ctl_body", _moved(place["root"], middle))
        pose.put("ctl_hips", _moved(place["hips"], at["hips"]))
        whole, hips, chest = (place[name].to_3x3() for name in ("root", "hips", "chest"))
        waist_at = place["hips"] @ (waist - at["hips"])
        pose.keep("help_chest", _about(whole, waist, waist_at))
        pose.turn("ctl_chest", _about(chest, waist, waist_at))
        pose.keep("help_head", _about(whole, neck, Vector()))
        pose.turn("ctl_head", _about(place["head"].to_3x3(), neck, Vector()))
        weapon = _moved(place["hand_r"], at["grip_r"])
        second = weapon.copy()
        for sign, side in standard.SIDES:
            foot = place[f"foot_{side}"]
            pose.put(f"ctl_foot_{side}", _moved(foot, at[f"foot_{side}"]))
            ankle, root = foot.translation, place["hips"] @ (at[f"leg_{side}"] - at["hips"])
            toward = (hips @ AHEAD + foot.to_3x3() @ AHEAD).normalized() + whole @ UP * 0.15
            knee = (root + ankle) / 2 + _aside(toward, ankle - root) * 0.5
            pose.move(f"ctl_knee_{side}", knee - (at[f"shin_{side}"] + Vector((0, 0, -KNEE_OUT))))
            _bend_toes(pose, side, foot, Vector(joints[f"toes_{side}"].at) - at[f"foot_{side}"])

            shoulder, elbow = arms[index][side]
            held = _moved(place[f"hand_{side}"], at[f"grip_{side}"])
            if side == "l":
                if both < 0.999 or last_free is None:
                    last_free = held
                pose.put("ctl_hand_l", last_free)
                pose.note("ctl_hand_l", BOTH, (both,))
                if both > 0.001: # where the constraint takes it
                    held = between(held, second @ Matrix.Translation(at["grip_r"] + second_hand - at["grip_l"]), both)
                pose.keep("ctl_hand_l", held)
            else:
                pose.put("ctl_hand_r", held)
            grip = held @ Matrix.Translation(at[f"grip_{side}"]) # where the hand really is, on the weapon or not
            pole = (shoulder + grip.translation) / 2 + _aside(elbow - shoulder, grip.translation - shoulder) * 0.5
            pose.move(f"ctl_elbow_{side}", pole - (at[f"fore_{side}"] + Vector((0, 0, ELBOW_OUT))))
            fist = reader[side].hold(shoulder, elbow, grip.translation, -grip.to_3x3().col[2])
            if frame[LAID[side]] > 0:
                fist = between(fist.to_4x4(), grip, frame[LAID[side]]).to_3x3()
            pose.turn(f"ctl_grip_{side}", _about(fist, at[f"grip_{side}"], Vector()))
            _raise_shoulder(pose, side, sign, chest.inverted() @ (grip.translation - shoulder), chest.inverted() @ (elbow - shoulder).normalized())
            for joint, degrees in fingers.bends(rig, frame[f"curl_{side}"], side).items():
                pose.bend(f"{joint}_{side}", (0, 0, 1), degrees * sign)
        if companion:
            _carry_companion(pose, companion, place, frame, at["grip_l"])
    return result


def _carry_companion(pose, companion, place, frame, grip):
    """In the hand its control goes along unseen, so that it leaves from there."""
    pose.put(controls.ITEM, _moved(place["item_l"] if frame[FREE] > 0.001 else place["hand_l"], grip))
    for noted, name in ((controls.FREE, FREE), (controls.PAGES, PAGES), (controls.SHUT, SHUT)):
        pose.note(controls.ITEM, noted, (frame[name],))
    for name, degrees in companion.turned(frame[PAGES], frame[SHUT]).items():
        pose.bend(name, AXIS, degrees)


def _begin_from(move, start):
    """Up to its first key the move goes evenly from another pose."""
    first = next(key for key in move["keys"] if key > 0)
    end = move["frames"][first]
    for frame in range(first):
        share = _smooth(0, first, frame)
        move["frames"][frame] = blend(start, end, share)


def _lead_weapon_around(frames, body, weapon, loops):
    """The left hand goes along if it holds the weapon too."""
    weapons = [np.array(placed(frame["hand_r"])) for frame in frames]
    for frame, old, new in zip(frames, weapons, blade.clear(weapons, _bodies(body, frames), weapon, loops)):
        if new is old:
            continue
        frame["hand_r"] = listed(new)
        left = np.array(placed(frame["hand_l"]))
        along = new @ np.linalg.inv(old) @ left
        frame["hand_l"] = listed(np.array(between(Matrix(left), Matrix(along), frame[HOLD])))


def _bodies(body, frames):
    return [blade.stand_ins(body, {name: np.array(place) for name, place in places(frame).items()}) for frame in frames]


def _arms(body, weapon, frames, clearing, loops):
    """Where shoulders and elbows are in each frame and how far the hands move, with the arms
    clear of each other."""
    at = body.places()
    offsets = [Vector(at[f"arm_{side}"]) - Vector(at["torso"]) for _sign, side in standard.SIDES]
    shoulders, middles, hands, chests = [], [], [], []
    for frame in frames:
        chest = placed(frame["chest"])
        shoulders.append([np.array(chest @ offset) for offset in offsets])
        middles.append([np.array(frame[f"elbow_{side}"][:3]) for _sign, side in standard.SIDES])
        hands.append([np.array(frame[f"hand_{side}"][:3]) for _sign, side in standard.SIDES])
        chests.append(np.array(chest))
    if clearing:
        middles, shifts = elbows.clear(body, weapon, shoulders, middles, hands, chests, [frame[HOLD] > 0.5 for frame in frames],
                                         [-np.array(placed(frame["hand_r"]))[:3, 2] for frame in frames], _bodies(body, frames), loops)
    else:
        shifts = np.zeros((len(frames), 3))
    sides = list(enumerate(side for _sign, side in standard.SIDES))
    return [{"shift": Vector(shifts[f])} | {side: (Vector(shoulders[f][i]), Vector(middles[f][i])) for i, side in sides} for f in range(len(frames))]


class _Pose:
    """One frame. Remembers where controls are, so that their children can be put in place."""

    def __init__(self, rig, channels):
        self.rig, self.channels, self.at = rig, channels, {}

    def note(self, bone, kind, value):
        self.channels.setdefault((bone, kind), []).append(tuple(value))

    def keep(self, bone, moved):
        """Where a bone is, given how the figure's axes move it from its rest. Writes nothing."""
        self.at[bone] = TURN @ moved @ BACK @ self.rig.data.bones[bone].matrix_local

    def _own(self, bone):
        rest, parent = self.rig.data.bones[bone].matrix_local, self.rig.data.bones[bone].parent
        return (self.at[parent.name] @ parent.matrix_local.inverted() @ rest).inverted() @ self.at[bone]

    def put(self, bone, moved):
        self.turn(bone, moved)
        self.note(bone, "location", self._own(bone).translation)

    def turn(self, bone, moved):
        self.keep(bone, moved)
        self.note(bone, "rotation_quaternion", self._own(bone).to_quaternion())

    def move(self, bone, offset):
        self.keep(bone, Matrix.Translation(offset))
        self.note(bone, "location", self._own(bone).translation)

    def bend(self, bone, axis, degrees):
        """Turns a joint about one of the figure's axes, as seen at rest."""
        rest = self.rig.data.bones[bone].matrix_local.to_3x3()
        about = rest.inverted() @ (TURN.to_3x3() @ Vector(axis))
        self.note(bone, "rotation_quaternion", Quaternion(about, np.radians(degrees)))


class _Hand:
    """Finds how a fist lies around a handle. The wrist bends a little, the handle lies across
    the palm, and the forearm rolls for the rest, never jumping from one side to the other."""

    def __init__(self, sign):
        self.sign, self.rolled = sign, 0.0

    def hold(self, shoulder, elbow, grip, aim):
        fore, upper = (grip - elbow).normalized(), (elbow - shoulder).normalized()
        hinge = upper.cross(fore)
        hinge = hinge.normalized() if hinge.length > 0.02 else Vector((1, 0, 0))
        wanted = fore.cross(aim)
        sure = float(np.clip((wanted.length - 0.12) / 0.4, 0, 1))
        if wanted.length > 0.001:
            roll = np.arctan2(hinge.cross(wanted).dot(fore), hinge.dot(wanted))
            roll += np.round((self.rolled - roll) / (2 * np.pi)) * 2 * np.pi
            self.rolled += (roll - self.rolled) * sure
        side = Quaternion(fore, float(np.clip(self.rolled, -ROLL, ROLL))) @ hinge
        across = side.cross(fore) # where a handle points that is held at a right angle
        lean = np.pi / 2 - fore.angle(aim)
        bent = float(np.clip(lean * 0.45, -WRIST_IN, WRIST_OUT))
        down, out = fore * np.cos(bent) - across * np.sin(bent), across * np.cos(bent) + fore * np.sin(bent)
        return Matrix((side, -down, -out)).transposed()


def _moved(place, origin):
    """What takes something from its rest at [origin] to a place."""
    return place @ Matrix.Translation(-origin)


def _about(basis, origin, to):
    return Matrix.Translation(to) @ basis.to_4x4() @ Matrix.Translation(-origin)


def _aside(direction, line):
    line = line.normalized()
    return (direction - line * direction.dot(line)).normalized()


def _smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return float(share * share * (3 - 2 * share))


def _bend_toes(pose, side, foot, ball):
    """Toes stay on the ground while the heel comes up."""
    pitch = np.degrees(np.arcsin(np.clip((foot.to_3x3() @ AHEAD).y, -1, 1)))
    height = (foot @ ball).y
    pose.bend(f"toes_{side}", (1, 0, 0), max(-pitch, 0) * 0.8 * (1 - _smooth(0.03, 0.12, height)))


def _raise_shoulder(pose, side, sign, reach, upper):
    """The shoulder goes along with an arm that reaches up or forward, and with a raised elbow."""
    up, forward = max(24 * _smooth(-0.15, 0.55, reach.y), 26 * _smooth(-0.95, 0.35, upper.y)), 16 * _smooth(0.15, 0.6, -reach.z) - 10 * _smooth(0.1, 0.5, reach.z)
    turn = Quaternion((0, 0, 1), np.radians(up * sign)) @ Quaternion((0, 1, 0), np.radians(forward * sign))
    pose.bend(f"shoulder_{side}", turn.axis, np.degrees(turn.angle))
