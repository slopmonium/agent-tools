"""How four paws go round in a walk, a trot or a gallop. A paw that carries weight moves exactly with
the ground, so it cannot slide. The trunk gets keys of its own, see prowling.swaying.

    Pace(stride=0.66, last=30, lands=WALK).keyed({"body": swaying(...), ...})

Longer strides need a lower [stance], or a trunk that stretches: a leg covers stride x stance on the
ground. WALK always has two or three paws down. In a GALLOP the hind paws push off together, and the
front ones catch the trunk after a moment in the air.

A charge or a leap with a run-up has a few rounds of a pace in the middle of it:

    Keyed(200, keys=joined(windup, rounds(GALLOPING, 78, 3), recovery))"""
from dataclasses import dataclass, field

import numpy as np

from kit.moves.gait import PULL, between, eased
from kit.moves.poses import Keyed

## When each paw lands, as a share of a round. The left hind paw begins it.
WALK = {"foot_l": 0.0, "hand_l": 0.25, "foot_r": 0.5, "hand_r": 0.75}
TROT = {"foot_l": 0.0, "hand_r": 0.0, "foot_r": 0.5, "hand_l": 0.5}
GALLOP = {"foot_l": 0.0, "foot_r": 0.09, "hand_l": 0.42, "hand_r": 0.53}


@dataclass(frozen=True)
class Pace:
    ## Metres that one round covers, and frames that it takes.
    stride: float
    last: int
    lands: dict = field(default_factory=lambda: dict(WALK))
    ## The share of a round that a paw is on the ground.
    stance: float = 0.62
    ## How far ahead of where they stand front and hind paws land. By default half of the way they stay down.
    ahead: tuple = (None, None)
    ## How far beside where they stand paws go, positive is wider.
    wider: float = 0.0
    ## How high front and hind paws swing, and when they are highest, as a share of the swing. The heel
    ## of a hind paw is far above it: too high a swing brings that to the hip, and the knee flips over.
    lift: tuple = (0.07, 0.06)
    highest: float = 0.45
    ## Degrees: the heel up when it leaves the ground, further up behind, and the toes up when it lands.
    push: float = 40.0
    kick: float = 25.0
    toes: float = 8.0

    def keyed(self, others):
        keys = {}
        for paw, lands in self.lands.items():
            frames = [self._paw((frame / self.last - lands) % 1.0, paw) for frame in range(self.last)]
            keys[paw], keys[f"sole_{paw}"] = ([(frame, pose[i]) for frame, pose in enumerate(frames)] for i in (0, 1))
        return Keyed(self.last, keys=keys | others, loop=True, stride=self.stride, main=list(range(0, self.last + 1, 3)))

    def on_the_ground(self, paw, frame):
        return (frame / self.last - self.lands[paw]) % 1.0 < self.stance

    def _paw(self, share, paw):
        """Its place and turn at a share of a round after it landed."""
        way = self.stride * self.stance
        pair = 0 if paw.startswith("hand") else 1
        ahead = self.ahead[pair]
        ahead = way / 2 if ahead is None else ahead
        side = self.wider if paw.endswith("r") else -self.wider
        if share < self.stance:
            landing = self.toes * max(1 - share / 0.08, 0.0)
            leaving = self.push * eased((share / self.stance - 0.55) / 0.45)
            return (side, 0.0, self.stride * share - ahead), (landing - leaving, 0.0, 0.0)
        swing = (share - self.stance) / (1 - self.stance)
        along = self.stride * (1 - self.stance)
        place = between(way - ahead, -ahead, along * PULL, along * PULL, swing)
        height = self.lift[pair] * np.sin(np.pi * swing ** (np.log(0.5) / np.log(self.highest)))
        pitch = -self.push - self.kick * np.sin(np.pi * min(swing / 0.6, 1.0)) + (self.push + self.toes) * eased((swing - 0.15) / 0.8)
        return (side, float(height), float(place)), (float(pitch), 0.0, 0.0)


def rounds(loop, first, count):
    """The keys of a loop that goes round [count] times from a frame on, for a move that does more than that."""
    return {part: [(first + turn * loop.last + key[0], *key[1:]) for turn in range(count) for key in keys] for part, keys in loop.keys.items()}


def joined(*stretches):
    """The keys of one stretch of a move after the other."""
    result = {}
    for keys in stretches:
        for part, more in keys.items():
            result[part] = result.get(part, []) + more
    return result
