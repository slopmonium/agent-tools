"""Moves arms out of each other's way, so that armoured arms go around each other and the chest.

An elbow can swing around the line from shoulder to hand. Where that is not enough, both hands
move a little together with the weapon they hold. For a whole move this finds the smoothest way
that keeps clear and stays near the old one."""
import numpy as np

from kit.moves import blade, paths

UPPER, FORE, HAND = 0.055, 0.058, 0.042 ## how thick each part of an arm is, with its plates
CHEST, CHEST_FROM, CHEST_TO = np.array([0.182, 0.150]), 0.08, 0.40 ## half-width and half-depth a forearm keeps out of, and heights above the torso's origin
SWINGS = np.radians(np.arange(-100, 101, 20))
SHIFTS = np.array([-0.10, -0.05, 0.0, 0.05, 0.10]) ## of the hands, along each axis
CLEAR, SMOOTH = 4000.0, 0.45 ## how much keeping clear counts, and how much moving evenly
POINTS = np.linspace(0, 1, 7)


def clear(body, weapon, shoulders, elbows, hands, chests, held, aims, bodies, loops=False):
    """Places by frame. The first three have a left and a right arm, chests are 4x4 turns that
    take the torso from its rest at the origin to its place, held says if both hands are on the
    weapon, aims are where it points and bodies what it must not touch, see blade.stand_ins. Gives
    the new elbows and how far the hands move."""
    arms = _Arms(body, weapon)
    count = len(hands)
    places = list(zip(shoulders, elbows, hands, chests, aims, bodies))
    # Hands only move around the time where swinging elbows is not enough.
    cost = np.stack([arms.crowding(*place, False) for place in places])
    stuck = np.array([cost[f].min() > 1e-5 and held[f] for f in range(count)])
    for f in range(count):
        if held[f] and stuck[max(f - 8, 0):f + 9].any():
            cost[f] = arms.crowding(*places[f], True)
    axes = [SWINGS / np.radians(20)] * 2 + [SHIFTS / 0.05] * 3
    chosen = paths.through(paths.staying(axes, [0.012] * 2 + [0.08] * 3) + CLEAR * cost, [SWINGS] * 2 + [SHIFTS] * 3, axes, SMOOTH, loops)
    swings, shifts = chosen[:, :2], chosen[:, 2:]
    bent = [[arms.bent(shoulders[f][side], elbows[f][side], hands[f][side] + shifts[f], swings[f, side]) for side in (0, 1)] for f in range(count)]
    return bent, shifts


class _Arms:
    """How long the arms of a body are, and what is in their way."""

    def __init__(self, body, weapon):
        upper, fore, palm = body.arm
        self.upper, self.lower, self.palm = upper, fore + palm, palm
        self.farthest = upper + fore + palm - 0.01
        self.weapon = weapon
        self.chest, self.chest_from, self.chest_to = CHEST * (body.shoulders * body.size, body.size), CHEST_FROM * body.trunk * body.size, CHEST_TO * body.trunk * body.size

    def bent(self, shoulder, elbow, hand, swing):
        """Where the elbow is, given where it was and how far it swings from there."""
        line = hand - shoulder
        length = min(np.linalg.norm(line), self.farthest)
        line = line / np.linalg.norm(line)
        reached = (self.upper**2 + length**2 - self.lower**2) / (2 * length)
        out = elbow - shoulder - line * np.dot(elbow - shoulder, line)
        out = out / np.linalg.norm(out) * np.sqrt(max(self.upper**2 - reached**2, 0))
        return shoulder + line * reached + out * np.cos(swing) + np.cross(line, out) * np.sin(swing)

    def crowding(self, shoulders, elbows, hands, chest, aim, body, shifting):
        """How deep parts go into each other, squared, for every choice."""
        result = np.full((len(SWINGS),) * 2 + (len(SHIFTS),) * 3, 1.0)
        still = np.zeros(3)
        for index in np.ndindex((len(SHIFTS),) * 3):
            shift = SHIFTS[list(index)]
            if not shifting and np.any(shift != still):
                continue
            moved = [hand + shift for hand in hands]
            far = sum(max(np.linalg.norm(moved[side] - shoulders[side]) - self.farthest, 0) for side in (0, 1))
            left, right = (self._parts(shoulders[side], elbows[side], moved[side]) for side in (0, 1))
            total = np.full((len(SWINGS),) * 2, float(far) ** 2)
            for i, (a, b, thick) in enumerate(left):
                for j, (c, d, other) in enumerate(right):
                    if not i == j == 2: # hands may touch on the handle
                        total += np.clip(thick + other - paths.apart(a[:, None], b[:, None], c[None], d[None]), 0, None) ** 2
            if self.weapon:
                total += blade.inside(moved[1], aim, body, self.weapon, 0.0)
                near, end = moved[1] + aim * (self.weapon.near + 0.12), moved[1] + aim * self.weapon.reach
                for a, b, thick in left[:2]:
                    total += (np.clip(thick + self.weapon.thick - paths.apart(a, b, near, end), 0, None) ** 2)[:, None]
                for start, last in self.weapon.past_the_hand():
                    near, end = moved[1] + aim * start, moved[1] + aim * last
                    for a, b, thick in right[:2]:
                        total += (np.clip(thick + self.weapon.thick - paths.apart(a, b, near, end), 0, None) ** 2)[None, :]
            result[(slice(None), slice(None), *index)] = total + self._in_chest(left[1], chest)[:, None] + self._in_chest(right[1], chest)[None, :]
        return result

    def _parts(self, shoulder, elbow, hand):
        """The three parts of an arm, for every swing."""
        bent = np.stack([self.bent(shoulder, elbow, hand, swing) for swing in SWINGS])
        shoulder, hand = np.broadcast_to(shoulder, bent.shape), np.broadcast_to(hand, bent.shape)
        along = (hand - bent) / self.lower
        wrist = hand - along * self.palm
        return (shoulder, bent, UPPER), (bent, wrist, FORE), (wrist, wrist + along * 0.06, HAND)

    def _in_chest(self, part, chest):
        a, b, _thick = part
        points = a[:, None] + (b - a)[:, None] * POINTS[None, :, None]
        own = (points - chest[:3, 3]) @ chest[:3, :3]
        depth = 1 - np.hypot(own[..., 0] / self.chest[0], own[..., 2] / self.chest[1])
        inside = (own[..., 1] > self.chest_from) & (own[..., 1] < self.chest_to)
        return (np.where(inside, np.clip(depth, 0, None), 0).max(axis=1) * self.chest.mean()) ** 2
