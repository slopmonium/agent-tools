"""Gives a move to somebody with other proportions. Turns stay as they are. Steps and the height of
the hips go by the length of the legs, reaches by the length of the arms. What touches something in
the world, such as a ledge or a planted weapon, has to be looked at afterwards."""
import numpy as np
from mathutils import Matrix, Vector

from kit.moves.neutral import HOLD, NUMBERS, listed, places


def fit(move, old, new):
    """[old] and [new] are bodies."""
    if old == new:
        return move
    a, b = old.places(), new.places()
    legs = b["hips"][1] / a["hips"][1]
    result = move | {"frames": [_frame(frame, _Offsets(a), _Offsets(b), legs, sum(new.arm) / sum(old.arm)) for frame in move["frames"]]}
    if "stride" in move:
        result["stride"] = move["stride"] * legs
    return result


class _Offsets:
    """Where joints are, seen from what carries them."""

    def __init__(self, places):
        at = {name: Vector(place) for name, place in places.items()}
        self.waist, self.neck = at["torso"] - at["hips"], at["head"] - at["torso"]
        self.shoulder = {side: at[f"arm_{side}"] - at["torso"] for side in "lr"}
        self.hip = {side: at[f"leg_{side}"] - at["hips"] for side in "lr"}
        self.foot = {side: at[f"foot_{side}"] for side in "lr"}


def _frame(frame, old, new, legs, arms):
    at = places(frame)
    result = {name: place.copy() for name, place in at.items()}
    for name in ("root", "hips"):
        result[name].translation = at[name].translation * legs
    result["chest"].translation = result["hips"] @ new.waist + (at["chest"].translation - at["hips"] @ old.waist) * legs
    result["head"].translation = result["chest"] @ new.neck + (at["head"].translation - at["chest"] @ old.neck) * legs
    for side in "lr":
        was, now = at["chest"] @ old.shoulder[side], result["chest"] @ new.shoulder[side]
        for name in (f"hand_{side}", f"elbow_{side}", *(("item_l",) if side == "l" else ())):
            result[name].translation = now + (at[name].translation - was) * arms
        was, now = at["hips"] @ old.hip[side], result["hips"] @ new.hip[side]
        result[f"foot_{side}"].translation = new.foot[side] + (at[f"foot_{side}"].translation - old.foot[side]) * legs
        result[f"knee_{side}"].translation = now + (at[f"knee_{side}"].translation - was) * legs
    if frame[HOLD] > 0.0: # both hands on one thing stay as far apart as they were
        along = at["hand_r"].inverted() @ at["hand_l"]
        share = frame[HOLD]
        result["hand_l"].translation = result["hand_l"].translation.lerp((result["hand_r"] @ along).translation, share)
    return {name: listed(place) for name, place in result.items()} | {name: frame[name] for name in NUMBERS}
