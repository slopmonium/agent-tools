"""The body that all parts are modelled on: where its joints are, the outline of its trunk, and how
sheets of cloth and hair hang from it. It stands straight, with its arms down.

Characters with other proportions are made from this one, see body.py."""
from dataclasses import dataclass

import numpy as np

from kit.shapes.form import Profile

HIP_HEIGHT, THIGH, SHIN, UPPER_ARM, FOREARM, PALM = 0.92, 0.45, 0.40, 0.28, 0.26, 0.03
SHOULDER, HIP = 0.158, 0.085 ## from the middle to the joints of arms and legs, for a bulk of 1
MIDDLE = 0.85 ## the height that the whole body turns about
WAIST, NECK = HIP_HEIGHT + 0.05, HIP_HEIGHT + 0.48
## How large the head is drawn, about the chin, and where that is, seen from the head's origin.
HEAD_SIZE, CHIN = 1.10, np.array([0.0, 0.045, -0.012])
CROWN = HIP_HEIGHT + 0.52 + CHIN[1] + 0.232 * HEAD_SIZE ## the top of the head without hair
## Elbows and knees are this far out of line, which tells Blender the way they fold.
BENT = 0.006
SIDES = ((-1, "l"), (1, "r"))


@dataclass
class Joint:
    parent: str
    at: tuple
    ## Where it points to: the next joint, or the end of what it moves.
    to: tuple


@dataclass
class Sheet:
    """Cloth or hair that hangs from a joint, as columns of joints around the body. Columns are
    degrees from the front toward the right hand. An outline has rows of height, half-width,
    half-depth and how far back, from the top to the hem. The title is one word."""
    title: str
    parent: str
    columns: list
    outline: list
    closed: bool = False
    ## What it hangs around, seen from the middle of the body: a place on a weapon, for a ribbon tied there.
    about: tuple = (0.0, 0.0, 0.0)

    def rows(self):
        return len(self.outline) - 1

    def place(self, column, row):
        angle = np.radians(self.columns[column])
        height, width, depth, back = self.outline[row]
        return np.array([np.sin(angle) * width, height, back - np.cos(angle) * depth]) + self.about

    def joint(self, column, row):
        return f"{self.title}_{column}_{row}"


def origins(bulk):
    """The places that parts are measured from."""
    shoulder, hip = SHOULDER * bulk, HIP * bulk
    result = {"hips": (0, HIP_HEIGHT, 0), "torso": (0, HIP_HEIGHT + 0.05, 0), "head": (0, HIP_HEIGHT + 0.52, 0)}
    for side, name in SIDES:
        top, leg = HIP_HEIGHT + 0.45, HIP_HEIGHT - 0.02
        result[f"arm_{name}"] = (shoulder * side, top, 0)
        result[f"fore_{name}"] = (shoulder * side, top - UPPER_ARM, 0)
        result[f"grip_{name}"] = (shoulder * side, top - UPPER_ARM - FOREARM - PALM, 0)
        result[f"leg_{name}"] = (hip * side, leg, 0)
        result[f"shin_{name}"] = (hip * side, leg - THIGH, 0)
        result[f"foot_{name}"] = (hip * side, leg - THIGH - SHIN, 0)
    return result


def skeleton(bulk, sheets):
    """Every joint that moves the mesh, parents first."""
    at = origins(bulk)
    joints = {
        "hips": Joint("", (0, 0.92, 0), (0, 0.97, 0)),
        "waist": Joint("hips", (0, 0.97, 0), (0, 1.07, 0)),
        "torso": Joint("waist", (0, 1.07, 0), (0, 1.40, 0)),
        "neck": Joint("torso", (0, 1.40, 0), (0, 1.455, 0)),
        "head": Joint("neck", (0, 1.455, 0), (0, 1.76, 0)),
    }
    for side, name in SIDES:
        arm, fore, grip = (np.array(at[f"{part}_{name}"]) for part in ("arm", "fore", "grip"))
        leg, shin, foot = (np.array(at[f"{part}_{name}"]) for part in ("leg", "shin", "foot"))
        wrist, elbow, knee = grip + (0, PALM, 0), fore + (0, 0, BENT), shin - (0, 0, BENT)
        knuckle, bend = grip + (0.030 * side, 0.012, 0), grip + (0.010 * side, -0.030, 0)
        ball = foot + (0, -0.040, -0.085)
        joints |= {
            f"shoulder_{name}": Joint("torso", (0.035 * side, 1.385, 0.01), tuple(arm)),
            f"pauldron_{name}": Joint(f"shoulder_{name}", tuple(arm), tuple(arm + (0, -0.10, 0))),
            f"swing_{name}": Joint(f"shoulder_{name}", tuple(arm), tuple(arm + (0, -0.08, 0))),
            f"arm_{name}": Joint(f"shoulder_{name}", tuple(arm), tuple(elbow)),
            f"fore_{name}": Joint(f"arm_{name}", tuple(elbow), tuple(wrist)),
            f"roll_{name}": Joint(f"fore_{name}", tuple(elbow + (wrist - elbow) * 0.18), tuple(wrist)),
            f"hand_{name}": Joint(f"roll_{name}", tuple(wrist), tuple(grip + (0, -0.03, 0))),
            f"fingers_{name}": Joint(f"hand_{name}", tuple(knuckle), tuple(bend)),
            f"tips_{name}": Joint(f"fingers_{name}", tuple(bend), tuple(grip + (-0.028 * side, -0.010, 0))),
            f"thumb_{name}": Joint(f"hand_{name}", tuple(grip + (-0.006 * side, 0.048, -0.020)), tuple(grip + (-0.036 * side, 0.004, -0.036))),
            f"item_{name}": Joint(f"hand_{name}", tuple(grip), tuple(grip + (0, 0, -0.12))),
            f"leg_{name}": Joint("hips", tuple(leg), tuple(knee)),
            f"shin_{name}": Joint(f"leg_{name}", tuple(knee), tuple(foot)),
            f"foot_{name}": Joint(f"shin_{name}", tuple(foot), tuple(ball)),
            f"toes_{name}": Joint(f"foot_{name}", tuple(ball), tuple(ball + (0, -0.005, -0.07))),
        }
    for sheet in sheets:
        for column in range(len(sheet.columns)):
            for row in range(sheet.rows()):
                parent = sheet.parent if row == 0 else sheet.joint(column, row - 1)
                joints[sheet.joint(column, row)] = Joint(parent, tuple(sheet.place(column, row)), tuple(sheet.place(column, row + 1)))
    return joints


def trunk(bulk):
    """Half-width, half-depth and how far back, by height above the torso's origin."""
    b = bulk
    return Profile([
        (-0.04, 0.124 * b, 0.1 * b, 0.0), (0.04, 0.115 * b, 0.092 * b, 0.0), (0.13, 0.095 * b, 0.08 * b, 0.0), (0.21, 0.101 * b, 0.084 * b, -0.004),
        (0.30, 0.119 * b, 0.1 * b, -0.01), (0.37, 0.13 * b, 0.1 * b, -0.008), (0.43, 0.13 * b, 0.084 * b, 0.0), (0.47, 0.095 * b, 0.066, 0.0), (0.495, 0.062, 0.056, 0.0),
    ])
