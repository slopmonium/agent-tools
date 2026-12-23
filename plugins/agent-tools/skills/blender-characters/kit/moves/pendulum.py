"""A free arm that swings with the steps: fastest in the middle, and slow where it turns around.

    "left": pendulum(32, behind=(-0.24, 0.85, 0.18), low=(-0.26, 0.81, 0.0), ahead=(-0.22, 0.87, -0.24))

Keys only at both ends of a swing leave out the middle, and the hand then stops as if it hit something."""
import numpy as np


def pendulum(last, behind, low, ahead, late=1.5, begin=0.0):
    """Keys for each frame of a round that goes over [last] frames, for a place or a direction. It is
    [behind] when the foot of its own side lands, at the share [begin] of a round (0 for the left
    and 0.5 for the right), and [late] frames after that. Let directions come later than places."""
    behind, low, ahead = (np.asarray(value, float) for value in (behind, low, ahead))
    keys = []
    for frame in range(last):
        along = -np.cos(2 * np.pi * ((frame - late) / last - begin)) # -1 is behind and 1 ahead
        value = low + (ahead - behind) / 2 * along + ((ahead + behind) / 2 - low) * along**2
        keys.append((frame, tuple(float(part) for part in value)))
    return keys
