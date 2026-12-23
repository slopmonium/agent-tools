"""The shapes of the hands that parts/figure.py grows out of the wrists: rings around the palm, the
thumb and the fingers, seen from the right elbow. A fist closes around a handle that runs along Z,
an open hand is at ease.

Around the palm there are 20 points, from the thumb's side over the back of the hand. Its last ring
is the row of knuckles: every second point belongs to two fingers, and one more between them, the
web, lets each finger begin with eight."""
import numpy as np

from kit.body.standard import FOREARM, PALM
from kit.shapes.form import Profile, bump, unit

GRIP = np.array([0.0, -FOREARM - PALM, 0.0])
FINGERS = [(-0.0300, 1.0), (-0.0105, 1.06), (0.0090, 1.0), (0.0275, 0.86)] ## where along the handle, and how large
KNUCKLES = np.array([-0.0415, -0.0385, -0.0300, -0.0203, -0.0105, -0.0008, 0.0090, 0.0183, 0.0275, 0.0360, 0.0390]) ## along the handle, from the thumb's side
FINGER = 0.0100 ## half the width of a middle-sized one


def _ring(at, ahead, dorsal, wide, deep):
    """Eight points around a finger, from the thumb's side of its back on. [dorsal] is where its nail points."""
    ahead = unit(np.asarray(ahead, float))
    up = unit(dorsal - ahead * np.dot(dorsal, ahead))
    side = np.cross(ahead, up)
    turn = np.radians(np.arange(8) * 45.0 - 45.0)
    # A little square, as fingers are.
    full = 1.0 + 0.05 * np.abs(np.sin(2 * turn))
    return at + np.outer(np.sin(turn) * full, side) * wide + np.outer(np.cos(turn) * full, up) * deep


def _digit(path, nails, wide, deep):
    path = np.asarray(path, float)
    ahead = np.gradient(path, axis=0)
    return [_ring(*each) for each in zip(path, ahead, np.broadcast_to(nails, path.shape), wide, deep)]


class _Hand:
    """What both have in common: a palm between the wrist and the knuckles."""
    end = (0.0, 0.0) ## the middle of the knuckles, outward and up
    half = 0.0115 ## how thick the hand is there
    thumb_path, thumb_nail = (), (0, 0, 0)

    def palm(self, degrees):
        """Rings of points at these degrees, which go around from the thumb's side."""
        step = np.round(np.asarray(degrees) / 18).astype(int) % 20
        behind = step <= 10 # the back of the hand
        place = np.where(behind, step, 20 - step)
        knuckles = self._knuckles(behind, place)
        turn = np.radians(degrees)
        wrist = np.stack([np.sin(turn) * 0.0215, np.zeros(20), -np.cos(turn) * 0.0275], axis=-1)
        rings = []
        for share, height, wider in ((0.10, -0.227, 1.03), (0.34, -0.241, 1.12), (0.60, -0.255, 1.22), (0.82, -0.269, 1.30), (1.0, None, 1.0)):
            ring = wrist * (wider, 1, wider) * (1 - share) + knuckles * share
            if height is not None:
                ring[:, 1] = height
                # The balls of the thumb and of the hand's outer edge.
                palm = np.where(behind, 0.0, 1.0)
                ring[:, 0] -= palm * (0.0060 * bump(ring[:, 2], -0.020, 0.013) * bump(height, -0.247, 0.016) + 0.0035 * bump(ring[:, 2], 0.024, 0.012) * bump(height, -0.243, 0.018))
            rings.append(ring)
        return rings

    def _knuckles(self, behind, place):
        out, up = self.end
        z = KNUCKLES[place]
        edge = (place == 0) | (place == 10)
        # Each finger's knuckle stands out, with a dip beside it.
        raised = np.where(place % 2 == 0, 1.0, 0.80)
        x = out + np.where(edge, 0.0, np.where(behind, 1.0, -1.0) * self.half * raised)
        return np.stack([x, up + self._arch(z), z], axis=-1)

    def webs(self):
        z = KNUCKLES[[3, 5, 7]]
        out, up = self.end
        return np.stack([np.full(3, out - 0.002), up + self._arch(z) - 0.0065, z], axis=-1)

    def _arch(self, z):
        """The middle finger begins lowest."""
        return 0.010 * ((z + 0.008) / 0.045) ** 2

    def thumb(self):
        """Out of the side of the palm, wide at its ball and flat at its tip."""
        along = np.linspace(0, len(self.thumb_path) - 1, len(self.thumb_path))
        path = np.stack(Profile([[at, *point] for at, point in zip(along, self.thumb_path)])(np.linspace(0, len(along) - 1, 9)), axis=-1)
        wide = np.array([0.0150, 0.0138, 0.0122, 0.0112, 0.0114, 0.0112, 0.0108, 0.0094, 0.0058])
        return _digit(path, np.array(self.thumb_nail, float), wide, wide * np.array([1, 1, 0.98, 0.95, 0.95, 0.90, 0.84, 0.76, 0.65]))


class Fist(_Hand):
    thumb_nail = (-0.55, -0.25, -0.80)

    def __init__(self, handle):
        self.handle = handle
        self.end = (handle + FINGER * 0.95, -0.284)
        out = handle + 0.0105
        self.thumb_path = [(-0.004, -0.250, -0.030), (-0.016, -0.262, -0.041), (-out * 0.86, -0.281, -0.043), (-out, -0.301, -0.033), (-out * 0.80, -0.315, -0.020)]

    def finger(self, number):
        z, size = FINGERS[number]
        thick = FINGER * size
        # Bent at the joints rather than evenly: 0 is the back of the hand, -90 beyond the handle.
        degrees = np.array([-8, -24, -40, -52, -66, -88, -108, -122, -136, -156, -178, -192]) - 3.0 * number * (number > 2)
        angle = np.radians(degrees)
        corner = 0.0035 * (bump(degrees, -50, 15) + 0.8 * bump(degrees, -122, 15))
        reach = self.handle + thick * 0.98 + corner
        path = GRIP + np.stack([np.cos(angle) * reach, np.sin(angle) * reach, np.full(12, z)], axis=-1)
        wide = thick * np.array([0.98, 0.96, 0.98, 1.03, 0.97, 0.93, 0.95, 0.98, 0.92, 0.88, 0.76, 0.48])
        outward = unit(path - GRIP * (1, 1, 1) - np.array([0, 0, z]))
        return _digit(path, outward, wide, wide * 0.98)


class Open(_Hand):
    end = (0.0140, -0.286)
    half = 0.0105
    thumb_path = [(-0.002, -0.250, -0.032), (-0.010, -0.264, -0.045), (-0.017, -0.284, -0.055), (-0.021, -0.305, -0.060), (-0.022, -0.324, -0.061)]
    thumb_nail = (0.25, 0.15, -0.95)

    def __init__(self, _handle):
        pass

    def finger(self, number):
        z, size = FINGERS[number]
        size *= 0.93
        long = (0.074, 0.083, 0.077, 0.061)[number]
        # Bent a little more toward the little finger, and spread a little.
        bent = np.radians((10, 13, 17, 22)[number])
        lean = (-0.060, -0.010, 0.030, 0.085)[number]
        share = np.array([0.07, 0.20, 0.34, 0.42, 0.50, 0.62, 0.69, 0.76, 0.86, 0.95, 1.0])
        gap = np.diff(np.concatenate([[0], share])) * long
        turned = bent * np.interp(share, [0, 0.34, 0.50, 0.69, 0.76, 1.0], [0.3, 0.8, 2.0, 2.4, 3.2, 3.4])
        path = np.array([self.end[0], self.end[1] + self._arch(z) - 0.002, z]) + np.cumsum(np.stack([-np.sin(turned) * gap, -np.cos(turned) * gap, lean * gap], axis=-1), axis=0)
        wide = FINGER * size * np.array([0.98, 0.93, 0.95, 0.99, 0.94, 0.88, 0.92, 0.88, 0.84, 0.70, 0.42])
        nails = np.stack([np.cos(turned), -np.sin(turned), np.zeros(11)], axis=-1)
        return _digit(path, nails, wide, wide * 0.94)


HANDS = {"fist": Fist, "open": Open}
