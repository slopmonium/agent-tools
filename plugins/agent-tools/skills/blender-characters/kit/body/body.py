"""The proportions of one character, and how the standard body becomes that one.

All parts are modelled on the standard body and know nothing of this. Every joint here has a
scale and a shift, and a point goes along with the joints that move it, by the same weights. So
an arm can be longer or a head larger, and whatever is worn stays on."""
from dataclasses import asdict, dataclass

import numpy as np

from kit.body import standard
from kit.body.standard import HIP_HEIGHT, SIDES

ANKLE = HIP_HEIGHT - 0.02 - standard.THIGH - standard.SHIN


@dataclass(frozen=True)
class Body:
    """How large things are compared with the standard body, 1.74 m without hair. [bulk] is how
    broad it is for its height, and [size] scales everything but the weapon."""
    bulk: float = 1.0
    size: float = 1.0
    head: float = 1.0
    neck: float = 1.0
    trunk: float = 1.0
    shoulders: float = 1.0
    hips: float = 1.0
    upper_arm: float = 1.0
    forearm: float = 1.0
    hand: float = 1.0
    thigh: float = 1.0
    shin: float = 1.0
    foot: float = 1.0

    @property
    def is_standard(self):
        return all(value == 1.0 for name, value in asdict(self).items() if name != "bulk")

    def origins(self):
        """The places that parts are measured from, on the standard body."""
        return standard.origins(self.bulk)

    def places(self):
        """Where parts are, as standard.origins says for the standard body."""
        joints = {"hips": "hips", "torso": "hips", "head": "neck"}
        joints |= {f"{part}_{side}": f"{joint}_{side}" for part, joint in (("arm", "arm"), ("fore", "fore"), ("grip", "item"), ("leg", "leg"), ("shin", "shin"), ("foot", "foot")) for _sign, side in SIDES}
        return {name: tuple(self._moved(joints[name], np.array(at, float), {})) for name, at in standard.origins(self.bulk).items()}

    def skeleton(self, sheets):
        """Every joint that moves the mesh, parents first."""
        parents = {sheet.title: sheet.parent for sheet in sheets}
        joints = standard.skeleton(self.bulk, sheets)
        if self.is_standard:
            return joints
        return {name: standard.Joint(joint.parent, tuple(self._moved(name, np.array(joint.at), parents)), tuple(self._moved(name, np.array(joint.to), parents))) for name, joint in joints.items()}

    def reshape(self, points, weights, sheets):
        """Points of the standard body, moved to where they are on this one. [weights] say which
        joints move them, as {joint: a share for each point}."""
        if self.is_standard:
            return points
        parents = {sheet.title: sheet.parent for sheet in sheets}
        return sum(share[:, None] * self._moved(joint, points, parents) for joint, share in weights.items())

    @property
    def middle(self):
        """The height that the whole body turns about."""
        return standard.MIDDLE * self.places()["hips"][1] / HIP_HEIGHT

    @property
    def arm(self):
        """Upper arm, forearm and palm."""
        return standard.UPPER_ARM * self.upper_arm * self.size, standard.FOREARM * self.forearm * self.size, standard.PALM * self.hand * self.size

    @property
    def leg(self):
        return standard.THIGH * self.thigh * self.size, standard.SHIN * self.shin * self.size

    def _moved(self, joint, points, parents):
        if self.is_standard:
            return points
        scale, shift = self._change(joint, parents)
        held = joint.startswith("item") or parents.get(joint.split("_")[0], "").startswith("item")
        return points * scale * self.size + np.asarray(shift) * (1.0 if held else self.size)

    def _change(self, joint, parents):
        """Scale and shift of what moves with a joint, before [size]."""
        knee = ANKLE * self.foot + standard.SHIN * self.shin
        hip = knee + standard.THIGH * self.thigh
        hips = hip + 0.02
        top, neck = hips + 0.45 * self.trunk, hips + 0.48 * self.trunk
        elbow = top - standard.UPPER_ARM * self.upper_arm
        wrist = elbow - standard.FOREARM * self.forearm
        grip = wrist - standard.PALM * self.hand
        old = standard.origins(1.0)
        old_top, old_elbow, old_wrist, old_grip = old["arm_r"][1], old["fore_r"][1], old["fore_r"][1] - standard.FOREARM, old["grip_r"][1]
        part, side = (joint.split("_") + [""])[:2]
        if joint[-1].isdigit():
            parent = parents[part]
            if parent == "head" or parent.startswith("item"):
                return self._change(parent, {})
            # What hangs ends as high above the floor as it did, for the figure's height.
            tall, broad = (hips / HIP_HEIGHT, self.hips) if parent == "hips" else (top / old_top, self.shoulders)
            return (broad, tall, broad), (0, 0, 0)
        sign = {"l": -1, "r": 1}.get(side, 0)
        shoulder, leg = standard.SHOULDER * self.bulk * sign, standard.HIP * self.bulk * sign
        out, aside = shoulder * (self.shoulders - 1), leg * (self.hips - 1)

        def about(at, to, scale):
            return scale, np.asarray(to, float) - np.asarray(at, float) * scale
        match part:
            case "hips":
                return about((0, HIP_HEIGHT, 0), (0, hips, 0), np.array((self.hips, self.trunk, 1)))
            case "waist":
                return about((0, HIP_HEIGHT, 0), (0, hips, 0), np.array(((self.hips + self.shoulders) / 2, self.trunk, 1)))
            case "torso" | "shoulder":
                return about((0, HIP_HEIGHT, 0), (0, hips, 0), np.array((self.shoulders, self.trunk, 1)))
            case "neck":
                return about((0, standard.NECK, 0), (0, neck, 0), np.array((1, self.neck, 1)))
            case "head":
                return about((0, standard.NECK + 0.055, 0), (0, neck + 0.055 * self.neck, 0), self.head)
            case "pauldron" | "swing":
                return about((shoulder, old_top, 0), (shoulder + out, top, 0), 1.0)
            case "arm":
                return about((shoulder, old_top, 0), (shoulder + out, top, 0), np.array((1, self.upper_arm, 1)))
            case "fore" | "roll":
                return about((shoulder, old_elbow, 0), (shoulder + out, elbow, 0), np.array((1, self.forearm, 1)))
            case "hand" | "fingers" | "tips" | "thumb":
                return about((shoulder, old_wrist, 0), (shoulder + out, wrist, 0), self.hand)
            case "item":
                # A weapon is as large as it is, whoever holds it.
                return 1.0 / self.size, np.array((shoulder + out, grip, 0)) * self.size - np.array((shoulder, old_grip, 0))
            case "leg":
                return about((leg, HIP_HEIGHT - 0.02, 0), (leg + aside, hip, 0), np.array((1, self.thigh, 1)))
            case "shin":
                return about((leg, ANKLE + standard.SHIN, 0), (leg + aside, knee, 0), np.array((1, self.shin, 1)))
            case "foot" | "toes":
                return about((leg, 0, 0), (leg + aside, 0, 0), self.foot)
        raise ValueError(f"The body has no joint named {joint}")


def fitted(tall, crown, chin, shoulders, hips, knees, wrists, shoulder_width, bulk=None):
    """Proportions read off a drawing. [tall] is how tall it is meant to be in metres, from the
    soles to its highest point, and all others are shares of that, as the ruler of
    reference/measure.py shows them: the top of the head without hair or hat, the chin, the joints of
    the arms, the top of the legs, the knees and the wrists of hanging arms, and how far the
    joints of the arms are apart. [bulk] is how broad it looks for its height, 1 being usual."""
    height, chin, shoulders, hips, knees, wrists, shoulder_width = (share * tall for share in (crown, chin, shoulders, hips, knees, wrists, shoulder_width))
    size = height / standard.CROWN # hands, feet and thickness go with this
    height, chin, shoulders, hips, knees, wrists, shoulder_width = (length / size for length in (height, chin, shoulders, hips, knees, wrists, shoulder_width))
    bulk = bulk or 1.0
    trunk = (shoulders - hips - 0.02) / 0.45
    chin_height, joint = HIP_HEIGHT + 0.52 + standard.CHIN[1], standard.NECK + 0.055
    head = (height - chin) / (standard.CROWN - chin_height)
    neck = (chin - (chin_height - joint) * head - (hips + 0.02 + 0.48 * trunk)) / 0.055
    arm = (shoulders - wrists) / (standard.UPPER_ARM + standard.FOREARM)
    found = {"bulk": bulk, "size": size, "head": head, "neck": float(np.clip(neck, 0.4, 2.0)), "trunk": trunk, "shoulders": shoulder_width / (2 * standard.SHOULDER * bulk),
             "upper_arm": arm, "forearm": arm, "thigh": (hips - knees) / standard.THIGH, "shin": (knees - ANKLE) / standard.SHIN}
    return Body(**{name: round(value, 3) for name, value in found.items()})
