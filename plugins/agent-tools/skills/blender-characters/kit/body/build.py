"""How much flesh is on the bones: broad or narrow, strong or slight, at the same skeleton.

body.py says where joints are, and moves depend on that. This only pushes the surface away from them
or draws it in, and whatever is worn goes along, as each point is pushed by where it is and by the
joints that move it. So a character can try on another build without touching parts or moves."""
from dataclasses import astuple, dataclass

import numpy as np

from kit.body import standard
from kit.body.skin import ANKLE, ELBOW, KNEE, smooth
from kit.body.standard import HIP, SHOULDER, UPPER_ARM, WAIST

SHOULDERS, HIPS = ELBOW + UPPER_ARM, standard.HIP_HEIGHT - 0.02
ARM, LEG = ("arm", "swing", "pauldron", "fore", "roll"), ("leg", "shin")
STILL = ("head", "item", "hand", "fingers", "tips", "thumb", "foot", "toes")


@dataclass(frozen=True)
class Build:
    """Compared with the standard body: 1.1 is a tenth thicker there. Beyond 0.85 and 1.4, look closely."""
    neck: float = 1.0
    chest: float = 1.0
    bust: float = 1.0
    waist: float = 1.0
    hips: float = 1.0
    seat: float = 1.0
    arms: float = 1.0
    forearms: float = 1.0
    thighs: float = 1.0
    calves: float = 1.0

    @property
    def is_standard(self):
        return all(value == 1.0 for value in astuple(self))

    def fill(self, points, weights, bulk=1.0, hung=()):
        """Points of the standard body, with this build. [weights] say which joints move them, as
        {joint: a share for each point}, and [hung] are the joints that cloth hangs from, by its title."""
        if self.is_standard:
            return points
        hung, result = dict(hung), points.astype(float).copy()
        for joint, share in weights.items():
            part, side = (joint.split("_") + [""])[:2]
            if joint[-1].isdigit():
                part, _, side = hung[part].partition("_")
            if part in STILL:
                continue
            sign = {"l": -1, "r": 1}.get(side, 0)
            if part in ARM:
                push = self._limb(points, SHOULDER * bulk * sign, sign, self._arm(points[:, 1]), SHOULDERS)
            elif part in LEG:
                push = self._limb(points, HIP * bulk * sign, sign, self._leg(points[:, 1]), HIPS)
                push[:, 2] += self._seat(points, bulk, smooth(-0.26, -0.03, points[:, 1] - WAIST))
            else:
                push = self._trunk(points, bulk)
                push[:, 2] += self._seat(points, bulk, 1.0)
            result += push * share[:, None]
        return result

    def _arm(self, height):
        """The muscle of the shoulder and the upper arm, the elbow, the forearm, and a wrist that hardly changes."""
        heights = np.array([ELBOW - 0.255, ELBOW - 0.18, ELBOW - 0.07, ELBOW, ELBOW + 0.07, SHOULDERS - 0.06, SHOULDERS + 0.06])
        upper, fore = self.arms - 1, self.forearms - 1
        return np.interp(height, heights, [fore * 0.25, fore * 0.7, fore, (upper + fore) * 0.35, upper * 0.9, upper, upper * 0.6])

    def _leg(self, height):
        heights = np.array([ANKLE, ANKLE + 0.10, KNEE - 0.11, KNEE, KNEE + 0.12, HIPS - 0.10, HIPS + 0.05])
        thigh, calf = self.thighs - 1, self.calves - 1
        return np.interp(height, heights, [calf * 0.2, calf * 0.6, calf, (thigh + calf) * 0.35, thigh * 0.8, thigh, thigh * 0.6])

    def _limb(self, points, middle, sign, more, root):
        """Away from the line through a limb. Less so on the inner side near the trunk, where there is no room."""
        away = np.stack([points[:, 0] - middle, np.zeros(len(points)), points[:, 2]], axis=1)
        inward = smooth(0.0, 0.04, -away[:, 0] * sign) * smooth(root - 0.20, root - 0.06, points[:, 1])
        reach = np.linalg.norm(away, axis=1)
        away *= (np.minimum(reach, 0.075) / np.maximum(reach, 1e-6))[:, None] # wide cuffs move as far as what is in them
        return away * (more * (1 - 0.75 * inward))[:, None]

    def _trunk(self, points, bulk):
        above = points[:, 1] - WAIST
        width, depth, back = standard.trunk(bulk)(np.clip(above, -0.04, 0.495))
        # What hangs below the hips keeps the distance that it has there.
        level = np.maximum(above, -0.03)
        side = np.interp(level, [-0.03, 0.03, 0.12, 0.25, 0.36, 0.42, 0.45, 0.48], [self.hips, self.hips, self.waist, (self.waist + self.chest * 2) / 3, self.chest, 1, 1 + (self.neck - 1) * 0.5, self.neck]) - 1
        angle = np.arctan2(points[:, 0], -(points[:, 2] - back))
        near = np.clip(np.hypot(points[:, 0] / width, (points[:, 2] - back) / depth), 0, 1)
        turned = np.degrees(np.abs(angle))
        push = np.stack([np.sin(angle) * width, np.zeros(len(points)), -np.cos(angle) * depth], axis=1) * (side * near)[:, None]
        front = np.exp(-((turned - 30) / 27) ** 2 - ((above - 0.325) / 0.060) ** 2)
        push[:, 2] -= near * (self.bust - 1) * 0.055 * front
        return push

    def _seat(self, points, bulk, low):
        """How far back, for hips and the tops of the legs alike, or there would be an edge between them.
        [low] says how much of it is left farther down: all of it for cloth, which hangs from there."""
        above = points[:, 1] - WAIST
        width, depth, back = standard.trunk(bulk)(np.clip(above, -0.04, 0.495))
        turned = np.degrees(np.abs(np.arctan2(points[:, 0], -(points[:, 2] - back))))
        near = np.clip(np.hypot(points[:, 0] / width, (points[:, 2] - back) / depth), 0, 1)
        return near * (self.seat - 1) * 0.050 * np.exp(-((turned - 160) / 45) ** 2) * smooth(0.115, -0.045, above) * low
