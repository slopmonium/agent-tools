"""The body of something that walks on four legs. Its parts are modelled where they belong on it, in
metres from the floor between its feet, so there is no standard body that they are fitted to.

Joints have the names that a person's have: arm, fore and hand are its front legs, leg, shin and foot
its hind legs. It stands on its fingers and toes. So tools and games that know one know the other."""
from dataclasses import dataclass, field

import numpy as np

from kit.body.standard import Joint

## The joints that every beast has, as {name: (parent, place, where it points to)}, with only the
## right one of two. Those of the trunk lie one behind the other from the hips to the head.
HOUND = {
    "hips": ("", (0, 0.460, 0.17), (0, 0.475, 0.03)),
    "waist": ("hips", (0, 0.475, 0.03), (0, 0.500, -0.08)),
    "torso": ("waist", (0, 0.500, -0.08), (0, 0.555, -0.30)),
    "neck": ("torso", (0, 0.555, -0.30), (0, 0.560, -0.40)),
    "head": ("neck", (0, 0.560, -0.40), (0, 0.520, -0.66)),
    "shoulder_r": ("torso", (0.060, 0.620, -0.17), (0.120, 0.460, -0.275)),
    "arm_r": ("shoulder_r", (0.120, 0.460, -0.275), (0.138, 0.325, -0.175)),
    "fore_r": ("arm_r", (0.138, 0.325, -0.175), (0.138, 0.115, -0.205)),
    "hand_r": ("fore_r", (0.138, 0.115, -0.205), (0.140, 0.040, -0.240)),
    "fingers_r": ("hand_r", (0.140, 0.040, -0.240), (0.142, 0.022, -0.330)),
    "leg_r": ("hips", (0.090, 0.440, 0.16), (0.118, 0.295, 0.065)),
    "shin_r": ("leg_r", (0.118, 0.295, 0.065), (0.112, 0.165, 0.235)),
    "foot_r": ("shin_r", (0.112, 0.165, 0.235), (0.112, 0.035, 0.185)),
    "toes_r": ("foot_r", (0.112, 0.035, 0.185), (0.112, 0.022, 0.110)),
}


@dataclass(frozen=True)
class Beast:
    ## Scales everything.
    size: float = 1.0
    ## How broad it is for its height.
    bulk: float = 1.0
    ## Those of HOUND, moved as this one needs them, and its own, such as jaw, ears and tail. Names
    ## must not end in a digit, which is for joints of cloth.
    joints: dict = field(default_factory=lambda: dict(HOUND))

    @property
    def is_standard(self):
        return self.size == 1.0 and self.bulk == 1.0

    @property
    def own(self):
        """The joints beyond those that every beast has."""
        return [name for name in self._both() if name not in HOUND and name.replace("_l", "_r") not in HOUND]

    def origins(self):
        """The places that parts are measured from: the floor."""
        return {"floor": (0.0, 0.0, 0.0)}

    def skeleton(self, sheets):
        """Every joint that moves the mesh, parents first."""
        result = {name: Joint(parent, self._at(at), self._at(to)) for name, (parent, at, to) in self._both().items()}
        for sheet in sheets:
            for column in range(len(sheet.columns)):
                for row in range(sheet.rows()):
                    parent = sheet.parent if row == 0 else sheet.joint(column, row - 1)
                    result[sheet.joint(column, row)] = Joint(parent, self._at(sheet.place(column, row)), self._at(sheet.place(column, row + 1)))
        return result

    def reshape(self, points, _weights, _sheets):
        return np.asarray(points, float) * self._scale()

    def _scale(self):
        return np.array([self.bulk, 1.0, 1.0]) * self.size

    def _at(self, place):
        return tuple(np.asarray(place, float) * self._scale())

    def _both(self):
        """Left ones too."""
        def other(name):
            return f"{name[:-2]}_l" if name.endswith("_r") else name
        result = {}
        for name, (parent, at, to) in self.joints.items():
            result[name] = (parent, at, to)
            if name.endswith("_r"):
                result[other(name)] = (other(parent), *((-x, y, z) for x, y, z in (at, to)))
        return result
