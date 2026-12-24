"""Moves as plain numbers, which any engine can write and any figure can be given.

A file is JSON: {"fps": 60, "body": {...}, "moves": {title: move}}. "body" are the proportions of
who it was made for, see body.body.Body, and can be left out for the standard body. A move is

    {"frames": [frame, ...], "keys": [frame numbers], "blows": [frame numbers], "loop": false, "stride": metres}

"keys" are the frames that matter most and where curves get their first keys. "blows" are the
frames a hit lands in. "stride" is the ground covered by one round of a walk or run, which is
played on the spot. "planted" are pairs of frames, from and to, in which the weapon rests on the
ground and has to stay where it is. "left_blows" says that the blows land with what the left hand
holds. Both can be left out. A frame holds places, each
[x, y, z, qx, qy, qz, qw] in metres, Y up, looking along -Z with the right hand at +X. A turn is the
one from rest, standing straight with arms down:

    root               turns and moves the whole body about its middle
    hips, chest, head  measured at the hips' centre, 5 cm above it, and at the top of the neck
    hand_l, hand_r     the middle of the fist. What it holds points along -Z from there
    foot_l, foot_r     the ankles
    elbow_*, knee_*    only where they are counts
    hold               1 while the left hand holds the right hand's weapon too, else 0

These can be left out:

    curl_l, curl_r     1 for a fist, 0 for an open hand. The right one is closed, the left one while it holds
    laid_l, laid_r     1 while a hand turns the way its place says, as on the ground, instead of going on
                       from the forearm around a handle, 0 by default
    raised_l, raised_r, ahead_l, ahead_r   degrees that a shoulder is up and ahead by itself, on top of how it
                       goes along with its arm
    item_l, free       where the thing of the left hand is, and 1 while it is there instead of in the hand
    pages, shut        how many of its leaves are turned, and how far it is closed, 0 to 1"""
import json

import numpy as np
from mathutils import Matrix, Quaternion

PLACES = ("root", "hips", "chest", "head", "hand_l", "hand_r", "foot_l", "foot_r", "elbow_l", "elbow_r", "knee_l", "knee_r")
HOLD, FREE, PAGES, SHUT = "hold", "free", "pages", "shut"
LAID = {"l": "laid_l", "r": "laid_r"}
SHRUG = {"l": ("raised_l", "ahead_l"), "r": ("raised_r", "ahead_r")}
NUMBERS = (HOLD, FREE, PAGES, SHUT, "curl_l", "curl_r", *LAID.values(), *SHRUG["l"], *SHRUG["r"]) ## what is no place


def load(path, fps):
    """The moves at another frame rate, and the proportions they were made for as a dictionary."""
    with open(path) as file:
        data = json.load(file)
    if "moves" not in data:
        data = {"moves": data}
    given = data.get("fps", 60)
    return {title: at_rate(checked(title, move), given, fps) for title, move in data["moves"].items()}, data.get("body", {})


def save(path, moves, fps, body, digits=4):
    def short(value):
        return [short(each) for each in value] if isinstance(value, (list, tuple)) else round(float(value), digits)
    written = {title: move | {"frames": [{name: short(value) for name, value in frame.items()} for frame in move["frames"]]} for title, move in moves.items()}
    with open(path, "w") as file:
        json.dump({"fps": fps, "body": body, "moves": written}, file, separators=(",", ":"))


def checked(title, move):
    """Says what is wrong with a move before it fails somewhere deeper."""
    if not move.get("frames"):
        raise ValueError(f"{title} has no frames")
    for number, frame in enumerate(move["frames"]):
        missing = [name for name in PLACES if name not in frame]
        if missing:
            raise ValueError(f"{title}, frame {number}: {', '.join(missing)} missing")
        wrong = [name for name in PLACES if len(frame[name]) != 7]
        if wrong:
            raise ValueError(f"{title}, frame {number}: {', '.join(wrong)} should have 7 numbers")
    last = len(move["frames"]) - 1
    planted = [end for ends in move.get("planted", []) for end in ends]
    outside = [at for at in (*move.get("keys", []), *move.get("blows", []), *planted) if not 0 <= at <= last]
    if outside:
        raise ValueError(f"{title} has {last + 1} frames, but keys, blows or a planted weapon at {outside}")
    return {"keys": [0, last], "blows": [], "loop": False} | move | {"frames": [_whole(frame) for frame in move["frames"]]}


def _whole(frame):
    """With everything that may be left out."""
    frame = {HOLD: 0.0} | frame
    return {FREE: 0.0, PAGES: 0.0, SHUT: 0.0, **dict.fromkeys((*LAID.values(), *SHRUG["l"], *SHRUG["r"]), 0.0), "curl_l": frame[HOLD], "curl_r": 1.0, "item_l": frame["hand_l"]} | frame


def places(frame):
    """What a frame holds, as matrices, without its numbers."""
    return {name: placed(value) for name, value in frame.items() if name not in NUMBERS}


def at_rate(move, given, wanted):
    if given == wanted or len(move["frames"]) == 1:
        return move
    frames, pace = move["frames"], given / wanted
    count = round((len(frames) - 1) / pace) + 1
    # The last frame stays the last, so a round still closes.
    places = np.linspace(0, len(frames) - 1, count)
    # A blow lands on a whole frame, or its corner would be cut off.
    moved = {name: [round(at / pace) for at in move[name]] for name in ("keys", "blows")}
    if "planted" in move:
        moved["planted"] = [[round(end / pace) for end in ends] for ends in move["planted"]]
    for old, new in zip(move["blows"], moved["blows"]):
        places[new] = old
    return move | moved | {"frames": [_frame_at(frames, at) for at in places]}


def hands_apart(moves):
    """How far apart two hands hold a weapon in these moves, or None."""
    both = [np.linalg.norm(np.subtract(frame["hand_l"][:3], frame["hand_r"][:3])) for move in moves.values() for frame in move["frames"] if frame[HOLD] > 0.99]
    return float(np.median(both)) if both else None


def _frame_at(frames, at):
    low = min(int(at), len(frames) - 2)
    return blend(frames[low], frames[low + 1], at - low)


def blend(one, two, share):
    """A frame between two others."""
    if share == 0.0:
        return dict(one)
    return {name: one[name] + (two[name] - one[name]) * share if name in NUMBERS else listed(between(placed(one[name]), placed(two[name]), share)) for name in one}


def placed(value):
    x, y, z, a, b, c, w = value
    return Matrix.Translation((x, y, z)) @ Quaternion((w, a, b, c)).to_matrix().to_4x4()


def listed(place):
    place = Matrix(place)
    turn = place.to_quaternion()
    return [*place.translation, turn.x, turn.y, turn.z, turn.w]


def between(a, b, share):
    turn = a.to_quaternion().slerp(b.to_quaternion(), share)
    return Matrix.Translation(a.translation.lerp(b.translation, share)) @ turn.to_matrix().to_4x4()
