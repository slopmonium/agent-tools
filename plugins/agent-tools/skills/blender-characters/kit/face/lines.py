"""Lines of a face as seen from the front, in metres from the chin: lids, brows and mouth. Those
of the eye are for her right side, at +X. A FaceLook says how they run, an Expression moves them."""
from dataclasses import dataclass

import numpy as np

from kit.shapes.form import curve
from kit.face.expression import CALM

MOUTH = np.array([0.0, 0.0302])
MM = 0.001
UPPER_COUNT, LOWER_COUNT = 23, 17 ## points of each lid, corners included
LIP_COUNT = 9 ## of each half lip, from the middle to the corner


def evenly(points, count):
    """[count] points along a smooth line, equally far apart."""
    line = curve(points, 200)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    at = np.linspace(0, along[-1], count)
    return np.stack([np.interp(at, along, line[:, i]) for i in range(line.shape[1])], axis=1)


def lids(look, face=CALM):
    """Upper and lower lid, each from the inner to the outer corner."""
    eye = look.eye
    upper, lower = evenly(eye.upper, UPPER_COUNT), evenly(eye.lower, LOWER_COUNT)
    line = np.array(eye.shut) * (1 - face.laughing) + np.array(eye.laugh) * face.laughing
    shut_up, shut_low = evenly(line, UPPER_COUNT), evenly(line, LOWER_COUNT)
    middle_up = np.sin(np.linspace(0, np.pi, UPPER_COUNT))[:, None]
    middle_low = np.sin(np.linspace(0, np.pi, LOWER_COUNT))[:, None]
    upper = upper + (shut_up - upper) * np.maximum(0.26 * face.droop * middle_up ** 0.7, face.closed)
    if face.droop < 0:
        upper = upper + (0, -2.6 * face.droop) * middle_up
    lower = lower + (shut_low + (0, -0.5) - lower) * face.closed + (0, 6.0 * face.raised * (1 - face.closed)) * middle_low
    return look.middle + upper * MM, look.middle + lower * MM


def brow(look, face=CALM, count=15):
    """From the inner end outward."""
    line = np.array(look.brow.line) * MM
    share = np.linspace(0, 1, len(line))
    line[:, 1] += face.brow_in * (1 - share) ** 1.3 + face.brow_out * share
    line[:, 0] -= face.knit * (1 - share)
    return look.middle + evenly(line, count)


@dataclass(frozen=True)
class Lips:
    """Edges of the opening, from the middle to her right corner."""
    upper: np.ndarray
    lower: np.ndarray


def lips(look, face=CALM):
    share = np.linspace(0, 1, LIP_COUNT)
    wide = look.mouth.wide * MM + face.wide
    corners = look.mouth.corners * MM + face.corners
    x = wide * np.sin(share * np.pi / 2)
    round_ = np.sqrt(np.clip(1 - share ** 1.7, 0, 1))
    lift = corners * share ** 2 - corners * 0.35 * (1 - share ** 2)
    bow = 0.00035 * np.sin(share * np.pi) - 0.0002 * (1 - share)
    opened = np.cos(share * np.pi / 2) # round where a closed mouth is nearly straight
    top = 0.00046 * round_ + bow + lift + face.open * 0.18 * opened
    low = -0.00054 * round_ + bow + lift - face.open * 0.92 * opened
    return Lips(MOUTH + np.stack([x, top], 1), MOUTH + np.stack([x, low], 1))
