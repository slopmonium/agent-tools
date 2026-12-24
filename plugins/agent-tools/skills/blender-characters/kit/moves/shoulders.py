"""How shoulders go along with their arms, and what a pose adds to it. Angles are degrees up and ahead."""
import numpy as np
from mathutils import Matrix, Quaternion

UP, AHEAD = (0, 0, 1), (0, 1, 0) ## what a right shoulder turns about, seen at rest. A left one turns the other way


def along(reach, upper):
    """What an arm takes its shoulder along by when it reaches up or ahead, or its elbow is raised. [reach] is where
    the hand is, and [upper] which way the upper arm points, both seen from the shoulder of an upright chest."""
    return max(24 * smooth(-0.15, 0.55, reach.y), 26 * smooth(-0.95, 0.35, upper.y)), 16 * smooth(0.15, 0.6, -reach.z) - 10 * smooth(0.1, 0.5, reach.z)


def turned(up, ahead, sign):
    return Quaternion(UP, np.radians(up * sign)) @ Quaternion(AHEAD, np.radians(ahead * sign))


def told(turn, sign):
    """The other way around: how far up and ahead a turn is."""
    _x, y, z = Matrix(turn.to_matrix()).to_euler("XYZ")
    return float(np.degrees(z)) * sign, float(np.degrees(y)) * sign


def smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return float(share * share * (3 - 2 * share))
