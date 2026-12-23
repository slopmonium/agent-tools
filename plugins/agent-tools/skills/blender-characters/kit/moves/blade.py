"""Keeps a long weapon out of the body of whoever swings it.

Between two poses a weapon takes the short way, which can lead through a shoulder. Here it is
turned, and moved a little, just enough to go around. Blows hardly change, as nothing is in
their way."""
import numpy as np

from kit.moves import paths
from kit.body.standard import SIDES, SHOULDER

TURNS = np.radians(np.arange(-75, 76, 25))
SHIFTS = np.array([-0.08, 0.0, 0.08])
CLEAR, SMOOTH, MARGIN = 6000.0, 0.15, 0.03


def clear(places, bodies, weapon, loops=False):
    """[places] are those of the right hand's weapon as 4x4 arrays. Gives new ones."""
    axes = [TURNS / np.radians(25)] * 2 + [SHIFTS / 0.04] * 3
    turned = [[_about_y(yaw) @ _about_x(pitch) for pitch in TURNS] for yaw in TURNS]
    shifts = np.stack(np.meshgrid(SHIFTS, SHIFTS, SHIFTS, indexing="ij"), axis=-1)
    stay = paths.staying(axes, [0.06, 0.06, 0.04, 0.04, 0.04])
    cost = np.empty((len(places), len(TURNS), len(TURNS), *shifts.shape[:3]))
    for index, (place, body) in enumerate(zip(places, bodies)):
        aims = np.einsum("yxij,j->yxi", np.array(turned), -place[:3, 2])
        hands = place[:3, 3] + shifts
        cost[index] = stay + CLEAR * inside(hands[None, None], aims[:, :, None, None, None], body, weapon)
    if all(frame.flat[np.argmin(stay)] < 1e-6 for frame in cost):
        return places
    chosen = paths.through(cost, [TURNS] * 2 + [SHIFTS] * 3, axes, SMOOTH, loops)
    turns, moves = chosen[:, :2], chosen[:, 2:]
    result = []
    for place, (yaw, pitch), move in zip(places, turns, moves):
        new = place.copy()
        new[:3, :3] = _about_y(yaw) @ _about_x(pitch) @ place[:3, :3]
        new[:3, 3] += move
        result.append(new)
    return result


def inside(hands, aims, body, weapon, margin=MARGIN):
    """How deep a weapon is in any part of the body, squared."""
    start, end = np.broadcast_arrays(hands + aims * weapon.near, hands + aims * weapon.reach)
    return sum(np.clip(thick + weapon.thick + margin - paths.apart(start, end, a, b, 15), 0, None) ** 2 for a, b, thick in body)


def stand_ins(body, place):
    """The solid parts of a body in one frame, as lines with a thickness. [place] has the joints
    of the frame as 4x4 arrays. Quicker than the real surfaces, which touch.py looks at."""
    at = {name: np.array(where) for name, where in body.places().items()}
    size, broad, head = body.size, body.shoulders * body.size, body.head * body.size

    def held(joint, *offset):
        return (place[joint] @ np.array([*offset, 1.0]))[:3]

    def chest(x, y, z):
        return held("chest", x * broad, y * body.trunk * size, z * size)

    def skull(x, y, z):
        return held("head", x * head, y * head, z * head)
    side = SHOULDER * body.bulk
    parts = [
        (chest(-0.05, 0.35, 0), chest(0.05, 0.35, 0), 0.105 * size), (chest(-0.04, 0.21, 0), chest(0.04, 0.21, 0), 0.105 * size), (chest(0, 0.44, 0), chest(0, 0.50, 0), 0.060 * size),
        (chest(-side, 0.41, 0), chest(-side, 0.38, 0), 0.105 * size), (chest(side, 0.41, 0), chest(side, 0.38, 0), 0.105 * size),
        (skull(0, 0.09, 0), skull(0, 0.20, 0.01), 0.120 * head), (skull(0, 0.26, 0.10), skull(0, 0.28, 0.13), 0.050 * head),
        (held("hips", -0.04 * size, 0.04 * size, 0), held("hips", 0.04 * size, 0.04 * size, 0), 0.115 * size),
    ]
    for _sign, name in SIDES:
        knee, foot = place[f"knee_{name}"][:3, 3], place[f"foot_{name}"][:3, 3]
        parts += [(held("hips", *(at[f"leg_{name}"] - at["hips"])), knee, 0.090 * size), (knee, foot, 0.065 * size)]
    return parts


def _about_y(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _about_x(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
