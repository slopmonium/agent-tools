"""How parts follow the joints. Each function here gives a rule: it takes points in the
figure's own coordinates and gives {joint: weights}, adding up to 1 at every point."""
import numpy as np

from kit.body.standard import HIP_HEIGHT, SHIN, THIGH, FOREARM, PALM, UPPER_ARM

ELBOW = HIP_HEIGHT + 0.45 - UPPER_ARM
GRIP = ELBOW - FOREARM - PALM
KNEE = HIP_HEIGHT - 0.02 - THIGH
ANKLE = KNEE - SHIN


def smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def rigid(joint):
    return lambda points: {joint: np.ones(len(points))}


def along(first, *bends, axis=1):
    """From one joint to the next along an axis. Each bend is a joint, where it begins to
    rule, and over how many metres either side of that. Going down, metres are negative."""
    def weigh(points):
        result, left = {first: np.ones(len(points))}, first
        for joint, at, reach in bends:
            share = smooth(at - reach, at + reach, points[:, axis])
            result[joint] = result[left] * share
            result[left] = result[left] * (1 - share)
            left = joint
        return result
    return weigh


def finger(grip):
    """Around a handle in the right hand, this far from the middle, from knuckles to tips."""
    def weigh(points):
        angle = np.degrees(np.arctan2(points[:, 1] - GRIP, points[:, 0] - grip))
        angle = np.where(angle > 40, angle - 360, angle)
        first, second = smooth(8, -38, angle), smooth(-92, -132, angle)
        return {"hand_r": 1 - first, "fingers_r": first * (1 - second), "tips_r": second * first}
    return weigh


def hanging(sheet):
    """The joints of a sheet that are nearest to a point."""
    columns, rows = np.array(sheet.columns), sheet.rows()
    heights = np.array([row[0] for row in sheet.outline])
    backs = np.array([row[3] for row in sheet.outline])

    def weigh(points):
        points = points - np.asarray(sheet.about)
        middle = np.interp(points[:, 1], heights[::-1], backs[::-1])
        angle = np.degrees(np.arctan2(points[:, 0], -(points[:, 2] - middle))) % 360
        sides = np.zeros((len(points), len(columns)))
        if sheet.closed:
            low = (np.searchsorted(columns, angle, side="right") - 1) % len(columns)
            high = (low + 1) % len(columns)
            share = ((angle - columns[low]) % 360) / ((columns[high] - columns[low]) % 360)
        else:
            low = np.clip(np.searchsorted(columns, angle, side="right") - 1, 0, max(len(columns) - 2, 0))
            high = np.minimum(low + 1, len(columns) - 1)
            share = np.clip((angle - columns[low]) / np.maximum(columns[high] - columns[low], 1e-6), 0, 1)
        every = np.arange(len(points))
        sides[every, low] += 1 - share
        sides[every, high] += share
        result, above = {sheet.parent: np.ones(len(points))}, np.ones(len(points))
        for row in range(rows):
            # A joint moves what is below it, so the change is around its height.
            reach = (heights[row] - heights[row + 1]) * 0.45
            here = smooth(heights[row] + reach, heights[row] - reach, points[:, 1])
            if row == 0:
                result[sheet.parent] = 1 - here
            else:
                for column in range(len(columns)):
                    result[sheet.joint(column, row - 1)] = result[sheet.joint(column, row - 1)] * (1 - here)
            for column in range(len(columns)):
                result[sheet.joint(column, row)] = above * here * sides[:, column]
            above = above * here
        return result
    return weigh


HEAD, TORSO = rigid("head"), rigid("torso")
SPINE = along("hips", ("waist", 0.97, 0.05), ("torso", 1.06, 0.055))
NECK = along("torso", ("neck", 1.405, 0.025), ("head", 1.462, 0.022))
# The rules for the right side. Pieces are mirrored together with theirs.
PAULDRON, FORE, ROLL, HAND, ITEM, THIGH_PLATE, SHIN_PLATE = (rigid(name + "_r") for name in ("pauldron", "fore", "roll", "hand", "item", "leg", "shin"))
SLEEVE = along("arm_r", ("fore_r", ELBOW, -0.045), ("roll_r", ELBOW - 0.10, -0.05), ("hand_r", ELBOW - FOREARM, -0.015))
LEG = along("leg_r", ("shin_r", KNEE, -0.06))
ANKLE_CLOTH = along("shin_r", ("foot_r", ANKLE, -0.03))
SHOE = along("foot_r", ("toes_r", -0.085, -0.018), axis=2)
THUMB = along("hand_r", ("thumb_r", GRIP + 0.040, -0.012))
OPEN_FINGER = along("hand_r", ("fingers_r", GRIP + 0.010, -0.010), ("tips_r", GRIP - 0.030, -0.010))
