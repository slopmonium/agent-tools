"""How trunk, arms and legs are shaped and how they follow the joints. parts/figure.py makes the body
of it, and loose clothes lie over the same surfaces with some ease: see Tube."""
import numpy as np

from kit.body.skin import ANKLE, ELBOW, KNEE, NECK, SPINE, smooth
from kit.body.standard import FOREARM, HIP, HIP_HEIGHT, SHOULDER, UPPER_ARM, WAIST
from kit.shapes.form import Profile, around, bump
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece

TOP = ELBOW + UPPER_ARM ## the height of the shoulders' joints
HALFWAY = 0.6 ## how far the joint "pauldron" swings with an arm, see rig/controls.py
ROOT = HIP_HEIGHT - 0.02 ## and of the hips'

## Down the middle of a limb, seen from its first joint: a place along it, then outward, up and back,
## then half its width seen from the front and from the side. Places are heights below the joint
## where a limb is straight, and count on upward where it bends into the trunk.
ARM = [
    (0.100, -0.112, -0.022, 0.004, 0.060, 0.066), (0.060, -0.072, -0.014, 0.003, 0.054, 0.062), (0.022, -0.034, -0.013, 0.002, 0.050, 0.058), (-0.018, -0.009, -0.033, 0.002, 0.0500, 0.0575), (-0.062, 0.003, -0.066, 0.002, 0.0515, 0.0580),
    (-0.105, 0.004, -0.105, 0.000, 0.0485, 0.0545), (-0.150, 0.002, -0.150, -0.003, 0.0435, 0.0500), (-0.195, 0.000, -0.195, -0.002, 0.0390, 0.0440), (-0.240, 0.000, -0.240, 0.002, 0.0355, 0.0385), (-0.275, 0.000, -0.275, 0.004, 0.0350, 0.0380),
    (-0.310, 0.001, -0.310, 0.002, 0.0385, 0.0405), (-0.350, 0.002, -0.350, 0.000, 0.0390, 0.0405), (-0.400, 0.001, -0.400, 0.000, 0.0345, 0.0365), (-0.455, 0.000, -0.455, 0.000, 0.0275, 0.0310), (-0.505, 0.000, -0.505, 0.000, 0.0220, 0.0275), (-0.538, 0.000, -0.538, 0.000, 0.0205, 0.0265)]
LEG = [
    (0.055, -0.006, 0.055, 0.006, 0.056, 0.076), (0.010, -0.002, 0.010, 0.007, 0.064, 0.081), (-0.050, 0.001, -0.050, 0.004, 0.0675, 0.080), (-0.120, 0.002, -0.120, -0.002, 0.0670, 0.077), (-0.200, 0.001, -0.200, -0.005, 0.0620, 0.071),
    (-0.290, -0.002, -0.290, -0.006, 0.0545, 0.062), (-0.370, -0.004, -0.370, -0.006, 0.0480, 0.054), (-0.425, -0.005, -0.425, -0.007, 0.0450, 0.0495), (-0.455, -0.005, -0.455, -0.007, 0.0450, 0.0490), (-0.500, -0.004, -0.500, 0.000, 0.0430, 0.0470),
    (-0.555, -0.001, -0.555, 0.010, 0.0470, 0.0540), (-0.610, 0.000, -0.610, 0.013, 0.0470, 0.0550), (-0.680, 0.000, -0.680, 0.010, 0.0400, 0.0460), (-0.755, 0.000, -0.755, 0.004, 0.0305, 0.0360), (-0.815, 0.000, -0.815, 0.000, 0.0265, 0.0320), (-0.850, 0.000, -0.850, 0.000, 0.0270, 0.0340)]


class Tube:
    """The surface of a right limb. Call it with degrees, from the front toward the outside, and places
    along the limb. [ease] is how far out something lies over it: metres, or a function of both."""

    def __init__(self, line, bulk):
        line = np.array(line)
        fine = np.linspace(line[0, 0], line[-1, 0], 120)[::-1]
        middle = Profile([row[:4] for row in line])(fine)
        way = np.gradient(np.stack(middle[:2], axis=-1), axis=0)
        self.fine, self.way = fine, way / np.linalg.norm(way, axis=1, keepdims=True)
        self.line, self.bulk = Profile(line), bulk

    def __call__(self, degrees, place, ease=0.0):
        x, y, z, wide, deep = self.line(place)
        ease = ease(degrees, place) if callable(ease) else ease
        turn = np.radians(degrees)
        # Across the limb, away from the body.
        aside, up = (np.interp(place, self.fine, self.way[:, i]) * sign for i, sign in ((1, 1), (0, -1)))
        out = np.sin(turn) * (wide * self.bulk + ease)
        return np.stack(np.broadcast_arrays(x + aside * out, y + up * out, z - np.cos(turn) * (deep * self.bulk + ease)), axis=-1)


def arm(bulk):
    return Tube(ARM, bulk)


def leg(bulk):
    return Tube(LEG, bulk)


def closer(line, count, joint, start=None, end=None):
    """Places along a limb, closer together around the joint that bends most."""
    ends = line[0][0] if start is None else start, line[-1][0] if end is None else end
    even = np.linspace(*ends, 400)
    share = np.cumsum(1 + 1.3 * bump(even, joint, 0.055))
    return np.interp(np.linspace(share[0], share[-1], count), share, even)


def by_halves(share):
    """How much belongs to the collarbone, to the joint that goes along with 0.6 of an arm's swing, and to
    the arm, for points that follow the arm by [share]. Blending straight from one end to the other
    flattens the shoulder of a raised arm, because the turn between them is too large."""
    low, high = np.clip(share / HALFWAY, 0, 1), np.clip((share - HALFWAY) / (1 - HALFWAY), 0, 1)
    return 1 - low, low - high, high


def along_arm(bulk):
    """How arms and sleeves go along: from the chest over the collarbone, then around the elbow, whose
    point belongs to the forearm, and twisting toward the wrist. The cap of the shoulder swings with
    the arm but does not twist with it, or it wrings the skin behind the armpit."""
    shoulder = SHOULDER * bulk

    def weigh(points):
        x, y, back = points[:, 0] - shoulder, points[:, 1] - TOP, points[:, 2]
        collar = smooth(-0.115, -0.045, x)
        # What lies on top of the joint stays with the collarbone, or a raised arm would press it down.
        above = smooth(-0.045, 0.020, y) * smooth(0.075, 0.000, x)
        upper = smooth(-0.075, 0.045, (x - y) / np.sqrt(2)) * (1 - 0.95 * above)
        fore = smooth(0.034, -0.034, points[:, 1] - ELBOW - 0.010 * smooth(0.0, 0.035, back))
        roll = smooth(-0.05, -0.18, points[:, 1] - ELBOW)
        hand = smooth(0.048, 0.004, points[:, 1] - ELBOW + FOREARM)
        resting, half, upper = by_halves(upper)
        whole, lower = collar * upper, collar * upper * fore
        twist = smooth(-0.020, -0.190, y)
        return {"torso": 1 - collar, "shoulder_r": collar * resting, "pauldron_r": collar * half, "swing_r": whole * (1 - fore) * (1 - twist), "arm_r": whole * (1 - fore) * twist, "fore_r": lower * (1 - roll), "roll_r": lower * roll * (1 - hand), "hand_r": lower * roll * hand}
    return weigh


def along_leg(bulk):
    """From the pelvis into the thigh, further down at the inside, and around the knee, whose cap goes
    halfway with the shin."""
    hip = HIP * bulk

    def weigh(points):
        inside = smooth(0.0, -0.06, points[:, 0] - hip)
        thigh = smooth(0.060, -0.060, points[:, 1] - ROOT + 0.045 * inside)
        front = smooth(0.0, -0.04, points[:, 2])
        reach = 0.036 + 0.022 * front
        shin = smooth(1.0, -1.0, (points[:, 1] - KNEE) / reach)
        foot = smooth(0.025, -0.025, points[:, 1] - ANKLE)
        return {"hips": 1 - thigh, "leg_r": thigh * (1 - shin), "shin_r": thigh * shin * (1 - foot), "foot_r": thigh * shin * foot}
    return weigh


def _throat(degrees, height):
    """Relief of a neck: on each side a muscle from behind the ear to the notch between the
    collarbones, the notch itself, and the hollow above each collarbone."""
    turned = np.abs(degrees)
    muscle = np.interp(height, [0.440, 0.550], [13, 108])
    ridge = 0.0042 * bump(turned, muscle, 15) * np.interp(height, [0.430, 0.446, 0.530, 0.552], [0.0, 1.0, 0.9, 0.3])
    notch = 0.0050 * bump(turned, 0, 9) * bump(height, 0.446, 0.013)
    hollow = 0.0048 * bump(turned, muscle + 40, 17) * bump(height, 0.457, 0.016)
    windpipe = 0.0022 * bump(turned, 0, 13) * bump(height, 0.505, 0.022)
    return ridge - notch - hollow + windpipe


## Half the width and depth of a neck and how far back it lies, by height above the waist. It leans
## forward toward the head, is slimmest below the jaw and fuller behind.
_NECK = [(0.497, 0.0405, 0.0420, 0.004), (0.515, 0.0362, 0.0392, 0.001), (0.535, 0.0360, 0.0400, 0.000), (0.558, 0.0385, 0.0440, 0.002)]


def trunk(bulk):
    """The surface from the groin to the jaw: takes degrees from the front, heights above the waist, and
    how far out something lies over it."""
    b = bulk
    rows = Profile([(-0.150, 0.112 * b, 0.050 * b, 0.004), (-0.115, 0.122 * b, 0.076 * b, 0.006), (-0.075, 0.1275 * b, 0.093 * b, 0.007), (-0.035, 0.1275 * b, 0.098 * b, 0.006), (0.010, 0.121 * b, 0.095 * b, 0.003), (0.060, 0.108 * b, 0.087 * b, 0.000),
                    (0.115, 0.0945 * b, 0.079 * b, -0.001), (0.170, 0.0950 * b, 0.080 * b, -0.003), (0.230, 0.1060 * b, 0.090 * b, -0.006), (0.300, 0.1200 * b, 0.102 * b, -0.009), (0.355, 0.1300 * b, 0.102 * b, -0.007), (0.395, 0.1350 * b, 0.092 * b, -0.002),
                    (0.425, 0.1260 * b, 0.079 * b, 0.004), (0.447, 0.102 * b, 0.067 * b, 0.008), (0.464, 0.073, 0.0565, 0.009), (0.480, 0.0525, 0.0475, 0.007), *_NECK])

    def surface(degrees, height, ease=0.0):
        width, depth, back = rows(height)
        turned = np.abs((degrees + 180) % 360 - 180)
        bone = 0.0036 * bump(turned, 40, 26) * bump(height, 0.430, 0.009) # the collarbones
        spine = -0.0045 * bump(turned, 180, 12) * bump(height, 0.17, 0.13)
        blades = 0.0035 * bump(turned, 146, 16) * bump(height, 0.335, 0.050)
        seat = 0.010 * bump(turned, 148, 26) * bump(height, -0.075, 0.045) - 0.006 * bump(turned, 180, 9) * bump(height, -0.085, 0.045)
        relief = np.where(height > 0.41, _throat(turned, height), 0.0) + spine + blades + seat + ease
        return around(degrees, width + relief, depth + relief + bone, height, back)
    return surface


def along_trunk(bulk):
    """The spine and the neck, and the collarbones, which take chest and shoulder blades along."""
    def weigh(points):
        x, height = np.abs(points[:, 0]) / bulk, points[:, 1] - WAIST
        share = 0.95 * smooth(0.012, 0.135, x) * smooth(0.255, 0.375, height)
        rest, right = along_neck(points), points[:, 0] > 0
        return {joint: weight * (1 - share) for joint, weight in rest.items()} | {"shoulder_r": share * right, "shoulder_l": share * ~right}
    return weigh


def along_neck(points):
    """The shoulders stay with the chest when the head turns."""
    result, bent = SPINE(points), NECK(points)
    share = 1 - smooth(0.052, 0.088, np.abs(points[:, 0]))
    result["torso"] = result["torso"] * (1 - share) + result["torso"] * bent["torso"] * share
    left = 1 - sum(result.values())
    above = np.maximum(bent["neck"] + bent["head"], 1e-9)
    return result | {joint: left * bent[joint] / above for joint in ("neck", "head")}


def sleeve(bulk, ease, start, end, stuff, inside="lining", thick=0.005, lift=None, extra=(), rows=26, shade=1.0):
    """Lies over the right arm between two places along it. Use pair() for both arms."""
    surface = arm(bulk)
    form = wrap(Pattern(np.linspace(-180, 180, 21), lines(start, end, rows, *extra), stuff), lambda degrees, place: surface(degrees, place, ease), thick, inside, lift, shade)
    return Piece(form, "arm_r", along_arm(bulk))
