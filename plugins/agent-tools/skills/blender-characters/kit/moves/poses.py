"""Moves described by key poses, each part of the body on its own timing.

    Keyed(100, blows=[24], keys={
        "hips": [(0, REST), (18, (0.02, 1.05, 0.02)), (24, (0, 0.65, -0.15), HIT), (100, REST)],
        "chest": [(0, REST), (19, (20, -6, 0)), (24, (-20, 0, 0), HIT), (100, REST)], ...})

A key is a frame, a value and maybe HIT: the part arrives there at full speed and stops dead.
Everything else runs smoothly through its keys and never swings past them. REST is how it is in
the ready pose, by(x, y, z) is that much away from it. Parts left out stay at rest.

    hips                    place of the hips' centre, in metres, Y up, forward is -Z
    pelvis, chest, head     degrees about X (positive leans back), Y (positive turns to the left), Z
    hand, aim, flat         place of the right fist, where what it holds points, and where its flat looks
    left, left_aim, left_flat   the same for the left hand while it is free
    hold                    1 while the left hand holds the weapon too
    curl, left_curl         1 for a fist, 0 for an open hand at ease, below 0 stretched
    laid, left_laid         1 while the hand lies the way its flat says, fingers away from it, as on the ground.
                            Otherwise it goes on from the forearm, and only its aim counts
    free                    1 while the thing of the left hand floats, 0 while it is in the hand
    item, item_aim, item_flat   where it floats, and how it is turned
    pages, shut             how many of its leaves are turned, and how far it is closed, 0 to 1
    ball_l, ball_r          place of the ball of the foot, which a foot turns on
    sole_l, sole_r          degrees, as above. -50 about X stands on the toes
    elbow_l, elbow_r        directions the elbows point to
    shrug_l, shrug_r        degrees that a shoulder is up and ahead by itself, on top of how it goes along with its arm
    hang_l, hang_r          degrees of the joints of an arm that hangs free: the upper arm ahead and out, the elbow bent,
                            the hand flopping ahead. It takes the place of hand, elbow and, where that has no keys, aim
    away                    metres that the whole body is away from where it stands, as in a leap back. All places are measured from there"""
from dataclasses import dataclass, field

import numpy as np
from mathutils import Matrix, Vector

from kit.moves import hanging, level
from kit.moves.neutral import FREE, HOLD, LAID, PAGES, SHRUG, SHUT, listed, places

HANG = {"r": "hang_r", "l": "hang_l"} ## arms that are posed by their joints
AWAY = "away"
ADDED = (*HANG.values(), AWAY) ## what a pose can say beyond what is read from a frame
PLACED = ("hips", "hand", "left", "item", "ball_l", "ball_r") ## the parts of a pose that are places
REST, HIT = None, "hit"
SHARP = 1.6 ## how much faster than the average of its way a part arrives at a HIT


@dataclass(frozen=True)
class Offset:
    amount: tuple


def by(x, y, z):
    return Offset((x, y, z))


@dataclass
class Keyed:
    last: int
    keys: dict
    blows: list = field(default_factory=list)
    loop: bool = False
    ## The frames curves get their first keys at. By default those of the hips.
    main: list = None
    ## Metres that one round of a walk or run covers.
    stride: float = None
    ## Pairs of frames, from and to, in which the weapon rests on the ground. Tools then leave it there.
    planted: list = field(default_factory=list)
    ## Whether the blows land with what the left hand holds, such as a shield.
    left_blows: bool = False


@dataclass
class Altered:
    """Other keys for a few parts of a move that is there, such as one arm of a walk. The rest stays
    as it is. In a loop the keys go round, so the last frame needs none. REST and by() mean the move
    as it is now, so by() adds up when it is made twice: rather give places."""
    keys: dict


## What a frame holds, and which parts of a pose it comes from.
TRUNK = {"hips", "pelvis", "chest"}
MADE_OF = {
    "hips": TRUNK, "chest": TRUNK, "head": TRUNK | {"head"}, HOLD: {HOLD},
    "hand_r": {"hand", "aim", "flat"}, "elbow_r": TRUNK | {"hand", "elbow_r"}, "hand_l": {"left", "left_aim", "left_flat"}, "elbow_l": TRUNK | {"left", "elbow_l"},
    "curl_r": {"curl"}, "curl_l": {"left_curl"}, LAID["r"]: {"laid"}, LAID["l"]: {"left_laid"}, FREE: {FREE}, PAGES: {PAGES}, SHUT: {SHUT}, "item_l": {"item", "item_aim", "item_flat", "left", "left_aim", "left_flat"},
    **{name: {f"shrug_{side}"} for side in "lr" for name in SHRUG[side]},
    **{f"foot_{side}": {f"ball_{side}", f"sole_{side}"} for side in "lr"}, **{f"knee_{side}": TRUNK | {f"ball_{side}", f"sole_{side}"} for side in "lr"},
}


def altered(change, move, body, weapon=None, strapped=False):
    """[move] in the neutral format with the change, and what is beyond reach, as from drawn()."""
    joints, last = _Joints(body, weapon, strapped), len(move["frames"]) - 1
    was = [joints.described(frame) for frame in move["frames"]]
    _check(change.keys, was[0])
    at = {name: track([(key[0], value_of(key[1], was[key[0]][name]), *key[2:]) for key in keys], last, move["loop"]) for name, keys in change.keys.items()}
    frames, beyond = [], {}
    for number, before in enumerate(move["frames"]):
        frame, far = joints.posed(was[number] | {name: values[number] for name, values in at.items()}, before)
        frames.append(before | {name: frame[name] for name, parts in MADE_OF.items() if parts & set(at)})
        _note(beyond, {name: far[name] for name in far if MADE_OF[name] & set(at)}, number)
    return move | {"frames": frames}, beyond


def drawn(keyed, ready, body, weapon=None, strapped=False):
    """The move in the neutral format, and how far beyond their reach hands and feet are at worst, as
    {"hand_r": (metres, frame), ...}. [ready] is the frame of the ready pose. The left hand holds the
    [weapon] too where the move says so. What it holds itself may be [strapped] to the forearm: then
    `left_aim` says where the top of the shield looks, and the elbow goes where that is possible."""
    joints = _Joints(body, weapon, strapped)
    rest = joints.described(ready)
    _check(keyed.keys, (*rest, *ADDED))
    added = {name: track(keyed.keys[name], keyed.last, keyed.loop) for name in ADDED if name in keyed.keys}
    at = added | {name: track([(key[0], value_of(key[1], rest[name]), *key[2:]) for key in keyed.keys.get(name, [(0, REST)])], keyed.last, keyed.loop) for name in rest}
    frames, beyond = [], {}
    for number in range(keyed.last + 1):
        frame, far = joints.posed(_moved_away(joints.hung({name: values[number] for name, values in at.items()}, keyed.keys)), ready)
        frames.append(frame)
        _note(beyond, far, number)
    keys = keyed.main or sorted({key[0] for key in keyed.keys.get("hips", [(0,)])} | {0, keyed.last, *keyed.blows})
    return {"frames": frames, "keys": keys, "blows": keyed.blows, "loop": keyed.loop} | ({"stride": keyed.stride} if keyed.stride else {}) | ({"planted": keyed.planted} if keyed.planted else {}) | ({"left_blows": True} if keyed.left_blows else {}), beyond


def _moved_away(of):
    return of | {name: np.asarray(of[name]) + of[AWAY] for name in PLACED} if AWAY in of else of


def _check(keys, known):
    unknown = set(keys) - set(known)
    if unknown:
        raise ValueError(f"No part is called {', '.join(sorted(unknown))}. There are {', '.join(known)}")


def _note(beyond, far, number):
    for name, distance in far.items():
        if distance > beyond.get(name, (0.0, 0))[0]:
            beyond[name] = distance, number


def value_of(value, rest):
    if value is REST:
        return rest
    return np.asarray(rest) + value.amount if isinstance(value, Offset) else value


def track(keys, last, round_and_round=False):
    """Smooth through all keys without swinging past them."""
    if round_and_round and len(keys) > 1:
        once = [key for key in keys if key[0] < last]
        keys = [(key[0] + shift, *key[1:]) for shift in (-last, 0, last) for key in once]
    frames = np.array([key[0] for key in keys], float)
    values = np.array([np.atleast_1d(key[1]) for key in keys], float)
    if len(keys) == 1:
        return np.repeat(values, last + 1, axis=0)
    gaps = np.diff(frames)[:, None]
    slopes = np.diff(values, axis=0) / gaps
    into = np.zeros_like(values)
    for i in range(1, len(keys) - 1):
        a, b = slopes[i - 1], slopes[i]
        one, two = 2 * gaps[i] + gaps[i - 1], gaps[i] + 2 * gaps[i - 1]
        same = a * b > 1e-12
        into[i] = np.where(same, (one + two) / (one / np.where(same, a, 1) + two / np.where(same, b, 1)), 0)
    out = into.copy()
    for i, key in enumerate(keys):
        if HIT in key[2:] and i > 0:
            into[i], out[i] = slopes[i - 1] * SHARP, 0
    result = np.empty((last + 1, values.shape[1]))
    for frame in range(last + 1):
        i = min(max(int(np.searchsorted(frames, frame, side="right")) - 1, 0), len(keys) - 2)
        gap = gaps[i, 0]
        t = min(max((frame - frames[i]) / gap, 0), 1)
        result[frame] = ((2 * t**3 - 3 * t * t + 1) * values[i] + (t**3 - 2 * t * t + t) * gap * out[i]
                         + (3 * t * t - 2 * t**3) * values[i + 1] + (t**3 - t * t) * gap * into[i + 1])
    return result


class _Joints:
    """Turns what a pose says into the places of joints on one body."""

    def __init__(self, body, weapon=None, strapped=False):
        self.strapped = strapped
        self.second = weapon.second if weapon else None
        places = {name: Vector(place) for name, place in body.places().items()}
        joints = body.skeleton([])
        self.waist, self.neck = places["torso"] - places["hips"], places["head"] - places["torso"]
        self.shoulder = {side: places[f"arm_{side}"] - places["torso"] for side in "lr"}
        self.hip = {side: places[f"leg_{side}"] - places["hips"] for side in "lr"}
        self.ball = {side: Vector(joints[f"toes_{side}"].at) - places[f"foot_{side}"] for side in "lr"}
        self.upper, fore, palm = body.arm
        self.lower = fore + palm
        self.thigh, self.shin = body.leg

    def described(self, frame):
        """A frame in the words of a pose."""
        at = places(frame)
        result = {"hips": at["hips"].translation[:], "pelvis": turned_by(at["hips"]), "chest": turned_by(at["chest"]), "head": turned_by(at["head"]), HOLD: (frame[HOLD],),
                  "curl": (frame["curl_r"],), "left_curl": (frame["curl_l"],), "laid": (frame[LAID["r"]],), "left_laid": (frame[LAID["l"]],), FREE: (frame[FREE],), PAGES: (frame[PAGES],), SHUT: (frame[SHUT],)}
        item = at["item_l"]
        result |= {"item": item.translation[:], "item_aim": (-item.to_3x3().col[2])[:], "item_flat": item.to_3x3().col[1][:]}
        for side, prefix in (("r", ""), ("l", "left_")):
            fist = at[f"hand_{side}"]
            result |= {"hand" if side == "r" else "left": fist.translation[:], f"{prefix}aim": (-fist.to_3x3().col[2])[:], f"{prefix}flat": fist.to_3x3().col[1][:]}
            shoulder = at["chest"] @ self.shoulder[side]
            result[f"elbow_{side}"] = _aside(at[f"elbow_{side}"].translation - shoulder, fist.translation - shoulder)[:]
            result[f"shrug_{side}"] = tuple(frame[name] for name in SHRUG[side])
            result[f"ball_{side}"] = (at[f"foot_{side}"] @ self.ball[side])[:]
            result[f"sole_{side}"] = turned_by(at[f"foot_{side}"])
        return result

    def hung(self, of, keyed):
        """The pose with the places of arms that hang free. A thing in the hand points where its keys say."""
        chest = _place(turned(of["chest"]), _place(turned(of["pelvis"]), of["hips"]) @ self.waist)
        for side, sign, name, aim in (("r", 1, "hand", "aim"), ("l", -1, "left", "left_aim")):
            if HANG[side] in of:
                shoulder = chest @ self.shoulder[side]
                elbow, hand, thumb = hanging.hung(shoulder, of[HANG[side]], sign, self.upper, self.lower)
                of |= {name: hand[:], f"elbow_{side}": (elbow - (shoulder + hand) / 2)[:]} | ({} if aim in keyed else {aim: thumb[:]})
        return of

    def posed(self, of, ready):
        hips = _place(turned(of["pelvis"]), of["hips"])
        chest = _place(turned(of["chest"]), hips @ self.waist)
        head = _place(turned(of["head"]), chest @ self.neck)
        frame = {"root": ready["root"], "hips": listed(hips), "chest": listed(chest), "head": listed(head), HOLD: float(of[HOLD][0]),
                 "curl_r": float(of["curl"][0]), "curl_l": float(of["left_curl"][0]), LAID["r"]: float(of["laid"][0]), LAID["l"]: float(of["left_laid"][0]), FREE: float(of[FREE][0]), PAGES: float(of[PAGES][0]), SHUT: float(of[SHUT][0])}
        far = {}
        for side, name, prefix in (("r", "hand", ""), ("l", "left", "left_")):
            fist = _place(_aimed(Vector(of[f"{prefix}aim"]), Vector(of[f"{prefix}flat"])), of[name])
            frame[f"hand_{side}"] = listed(fist)
            shoulder = chest @ self.shoulder[side]
            if side == "l":
                frame["item_l"] = listed(_place(_aimed(Vector(of["item_aim"]), Vector(of["item_flat"])), of["item"])) if frame[FREE] > 0 else frame["hand_l"]
            hand = fist.translation if side == "r" else self._left_hand(fist, _place(_aimed(Vector(of["aim"]), Vector(of["flat"])), of["hand"]), of[HOLD][0])
            far[f"hand_{side}"] = max((hand - shoulder).length - self.upper - self.lower + 0.005, 0)
            toward = Vector(of[f"elbow_{side}"])
            if side == "l" and self.strapped:
                toward = level.toward(shoulder, hand, self.upper, self.lower, toward, Vector(of["left_aim"]))
            frame[f"elbow_{side}"] = _middle(shoulder, hand, self.upper, self.lower, toward)
            frame |= {name: float(value) for name, value in zip(SHRUG[side], of[f"shrug_{side}"])}
            sole = turned(of[f"sole_{side}"])
            foot = _place(sole, Vector(of[f"ball_{side}"]) - sole @ self.ball[side])
            frame[f"foot_{side}"] = listed(foot)
            hip = hips @ self.hip[side]
            far[f"foot_{side}"] = max((foot.translation - hip).length - self.thigh - self.shin + 0.002, 0)
            toward = (hips.to_3x3() @ Vector((0, 0, -1)) + sole @ Vector((0, 0, -1))).normalized() + Vector((0, 0.15, 0))
            frame[f"knee_{side}"] = _middle(hip, foot.translation, self.thigh, self.shin, toward)
        return frame, far

    def _left_hand(self, free, right, holding):
        """Where it is, which may be on the weapon that the right hand leads."""
        if self.second is None or holding <= 0.0:
            return free.translation
        return free.translation.lerp(right @ Vector((0, 0, self.second)), holding)


def _middle(start, end, upper, lower, toward):
    """Where a limb of two parts bends."""
    line = end - start
    length = min(line.length, upper + lower - 0.001)
    along = (upper**2 + length**2 - lower**2) / (2 * length)
    return [*(start + line.normalized() * along + _aside(toward, line) * max(upper**2 - along**2, 0) ** 0.5), 0.0, 0.0, 0.0, 1.0]


def _aside(direction, line):
    line = line.normalized()
    return (direction - line * direction.dot(line)).normalized()


def _aimed(aim, flat):
    aim = aim.normalized()
    flat = _aside(flat, aim)
    return Matrix((flat.cross(-aim), flat, -aim)).transposed()


def turned(degrees):
    """What turns by so many degrees about Y, then X, then Z."""
    x, y, z = np.radians(degrees)
    return Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")


def turned_by(place):
    """The degrees again."""
    # The one of the two answers that has no needless half turns.
    x, y, z = place.to_3x3().to_euler("ZXY")
    return tuple(np.degrees((x, y, z)))


def _place(basis, at):
    return Matrix.Translation(at) @ basis.to_4x4()
