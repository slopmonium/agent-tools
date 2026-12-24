"""What the tools have to know about a thing in the right hand. It points along -Z from there, and
is swung along its own X axis: an edge or a hammer's face lies on that side."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Weapon:
    ## The stretch that must stay out of the body, and how thick it is there, in metres from the hand.
    ## Below zero it begins behind the hand, as the shaft of a spear does.
    ## With [near] back at the pommel of a hammer, blows are tipped up to keep the pommel clear.
    near: float = 0.20
    reach: float = 1.0
    thick: float = 0.03
    ## Two if it looks the same after half a turn about its length, like a sword with two edges.
    edges: int = 2
    ## How far below the first hand the second holds it.
    second: float = 0.13

    def past_the_hand(self):
        """The stretches that could cut the arm which holds it: not those right beside the hand."""
        if self.near >= 0:
            return [(self.near + 0.12, self.reach)]
        return [(0.32, self.reach), (self.near, -0.18)]
