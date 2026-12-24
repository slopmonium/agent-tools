"""Finds the elbow for an arm with a shield strapped to it. The top of the shield is at right angles to
the forearm, so whether it stands upright or leans is up to the elbow."""
import numpy as np
from mathutils import Vector

HINT = 0.04 ## how much it counts where the elbow was asked to point, against how the shield leans
STEPS = 180


def toward(shoulder, hand, upper, lower, hint, top):
    """Which way the elbow has to point, seen from the line between [shoulder] and [hand], so that the
    top of the shield can look along [top]. Of the ways that do, the one closest to [hint]. The shorter
    [top] is, the less it counts against the hint."""
    line = hand - shoulder
    length, ahead = min(line.length, upper + lower - 0.001), line.normalized()
    along = (upper**2 + length**2 - lower**2) / (2 * length)
    out = max(upper**2 - along**2, 0) ** 0.5
    first = (hint - ahead * hint.dot(ahead)).normalized()
    middle, first, second = np.array(ahead * (along - length)), np.array(first), np.array(ahead.cross(first))
    turn = np.linspace(-np.pi, np.pi, STEPS, endpoint=False)

    def wrong(turn):
        forearm = middle + out * (np.cos(turn)[:, None] * first + np.sin(turn)[:, None] * second)
        lean = forearm @ np.array(top) / lower
        return lean**2 + HINT * (1 - np.cos(turn))

    best = turn[np.argmin(wrong(turn))]
    for finer in (1.0, 0.1): # so that it does not go in steps from frame to frame
        near = best + np.linspace(-1, 1, 21) * finer * 2 * np.pi / STEPS
        best = near[np.argmin(wrong(near))]
    return Vector(np.cos(best) * first + np.sin(best) * second)
