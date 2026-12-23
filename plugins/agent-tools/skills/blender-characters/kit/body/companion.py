"""A book, or something else with two halves and leaves, that lies on the left palm and can leave
it. In the hand's coordinates it runs from the wrist (-X) to the fingers (+X) with its upper side to
+Y, and for who reads it the right half is at +Z."""
from dataclasses import dataclass

import numpy as np

from kit.body.standard import Joint

ITEM = "item_l"
HALVES = {"right": 1, "left": -1}
AXIS = (-1, 0, 0) ## turns the right half up and over to the left


@dataclass(frozen=True)
class Companion:
    ## Where the halves turn: height above the middle of the hand, and distance from the spine.
    spine: float = 0.0
    apart: float = 0.02
    ## Degrees that each half turns until it is shut.
    shut: float = 74.0
    ## Leaves that turn over, one after another, how many degrees they go, and how much later each
    ## begins than the one before, as a share of its own turn.
    leaves: int = 0
    over: float = 140.0
    later: float = 0.45

    def leaf_names(self):
        return [f"{ITEM}_{chr(ord('a') + leaf)}" for leaf in range(self.leaves)]

    def joints(self, skeleton):
        """By name, for a skeleton that has the hand's own item. Leaves lie on the right half."""
        spine = np.array(skeleton[ITEM].at) + (0, self.spine, 0)
        joint = lambda parent, at: Joint(parent, tuple(at), tuple(at + np.array(AXIS) * 0.10))
        result = {f"{ITEM}_{half}": joint(ITEM, spine + (0, 0, way * self.apart)) for half, way in HALVES.items()}
        return result | {name: joint(f"{ITEM}_right", spine) for name in self.leaf_names()}

    def turned(self, pages, shut):
        """Degrees about AXIS for each joint, when [pages] of the leaves are turned and the whole
        is [shut], both from 0 to 1."""
        at = float(pages) * (1 + (self.leaves - 1) * self.later)
        shares = np.clip(at - np.arange(self.leaves) * self.later, 0, 1)
        halves = {f"{ITEM}_{half}": way * float(shut) * self.shut for half, way in HALVES.items()}
        return halves | dict(zip(self.leaf_names(), shares * shares * (3 - 2 * shares) * self.over))
