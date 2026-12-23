"""Keys for moves in which the whole body goes around: spins on the ground and somersaults.

Between two places on a circle ordinary keys take the short way, through the body. These functions
turn a few keys into one for each frame, which can stand in a list with ordinary ones:

    "hand": [(0, REST), *circling([(8, 70, 0.46, 1.1), (22, 378, 0.48, 1.0)]), (60, REST)]

After a full turn angles have to stay beyond it until the end of the move: use turned_on() for the
ready pose instead of REST, which would unwind the turn."""
import numpy as np

from kit.moves.poses import _turned, track


def circling(keys):
    """Around the figure. A key is a frame, degrees to the left of straight ahead, how far out and how
    high, and maybe HIT. For a direction, out and high are 1 and its slope."""
    return [(frame, (-np.sin(np.radians(way)) * out, high, -np.cos(np.radians(way)) * out)) for frame, (way, out, high) in _each([(key[0], key[1:4], *key[4:]) for key in keys])]


def tumbling(parts, hips, pitch, standing):
    """Over head and heels: [parts] are keys as if the body stayed upright, with its hips [standing]
    high. They are turned about the hips by [pitch], keys in degrees that are negative forward.
    Gives them back with a key for each frame, the hips too."""
    middle, over, result = dict(_each(hips)), dict(_each(pitch)), {"hips": _each(hips)}
    for name, keys in parts.items():
        frames = []
        for frame, value in _each(keys):
            if name in ("pelvis", "chest", "head") or name.startswith("sole"):
                frames.append((frame, (value[0] + over[frame][0], *value[1:])))
                continue
            turn = np.array(_turned((over[frame][0], 0, 0)))
            direction = name.endswith(("aim", "flat")) or name.startswith("elbow")
            frames.append((frame, tuple(turn @ value if direction else turn @ (value - (0, standing, 0)) + middle[frame])))
        result[name] = frames
    return result


def turned_on(degrees, over=0.0, around=0.0):
    """The same angles after full turns [over] in X or [around] in Y."""
    return degrees[0] + over, degrees[1] + around, degrees[2]


def _each(keys):
    first = keys[0][0]
    values = track([(key[0] - first, *key[1:]) for key in keys], keys[-1][0] - first)
    return [(first + number, value) for number, value in enumerate(values)]
