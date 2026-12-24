"""Arms posed by their joints: the shoulder swings, the elbow gives way later, and the wrist last of all.

    "hang_l": swinging(32, ahead=(-24, 22), bend=(12, 46), out=7, wrist=16)

A hand that is only led along a path leaves the joints to follow, so the elbow keeps its angle and the arm
looks like one stiff piece, however far the hand goes. Use this where an arm hangs free, as in a walk."""
import numpy as np
from mathutils import Matrix, Vector

DOWN = Vector((0, -1, 0))
GIVES = 0.45 ## the share of a tilted handle that the wrist takes on, see carry.py


def swinging(last, ahead, bend, out=6.0, wrist=0.0, begin=0.0, late=0.04, gives=0.09, trails=0.17):
    """Keys for each frame of a round over [last] frames. Degrees: how far the upper arm goes back and [ahead],
    how far the elbow is bent at least and at most, how far the arm is held [out], and how far the hand flops.
    The arm is behind when the foot of its own side lands, at the share [begin] of a round. The other shares of
    a round are how much later than that the shoulder, the elbow and the wrist are."""
    def wave(low, high, delay):
        return (low + high) / 2 - (high - low) / 2 * np.cos(2 * np.pi * (np.arange(last) / last - begin - delay))
    parts = wave(*ahead, late), out + 0 * np.arange(last), wave(*bend, late + gives), wave(-wrist, wrist, late + trails)
    return [(frame, tuple(float(part[frame]) for part in parts)) for frame in range(last)]


def hung(shoulder, angles, sign, upper, lower):
    """Where the elbow and the hand of an arm are that hangs from a [shoulder] like this, and where the hand's
    thumb points. [sign] is 1 for the right arm. It swings straight ahead, not with a chest that turns."""
    ahead, out, bend, wrist = angles
    side = Matrix.Rotation(np.radians(out * sign), 3, "Z")
    def along(degrees):
        return side @ (Matrix.Rotation(np.radians(degrees), 3, "X") @ DOWN)
    elbow = shoulder + along(ahead) * upper
    hand = elbow + along(ahead + bend) * lower
    return elbow, hand, along(ahead + bend + 90 + wrist / GIVES)
