"""What makes one modelled face different from another: its lines and its colours. A character's
script gives one of these as `modelled_face`.

Lines are seen from the front and in millimetres from the middle of her right eye, which is on the
left of a picture: x goes from the nose outward, y up."""
from dataclasses import dataclass, field

import numpy as np

INK = (0.160, 0.103, 0.152)


@dataclass(frozen=True)
class EyeShape:
    ## Metres from the chin and the middle line.
    middle: tuple = (0.0362, 0.0838)
    ## The lids from the inner to the outer corner, open and shut, and how the line of shut eyes
    ## bends in a laugh.
    upper: tuple = ((-18.2, -5.6), (-16.4, 0.4), (-11.8, 6.8), (-4.4, 10.7), (4.6, 11.3), (12.6, 9.0), (17.6, 4.6), (20.2, 0.4))
    lower: tuple = ((-18.2, -5.6), (-14.6, -9.4), (-8.0, -12.4), (0.5, -13.4), (8.6, -12.2), (15.0, -7.8), (20.2, 0.4))
    shut: tuple = ((-18.2, -5.0), (-14.6, -8.0), (-8.0, -10.8), (0.5, -11.8), (8.6, -10.6), (14.8, -7.0), (20.0, -1.6))
    laugh: tuple = ((-18.0, -7.5), (-14.6, -3.4), (-8.0, 0.8), (0.5, 2.4), (8.6, 1.0), (14.8, -3.0), (19.6, -7.6))
    ## Half the width and height of the iris.
    iris: tuple = (12.1, 14.6)
    ## How heavy the upper lashes are, and how far they reach past the corner.
    lashes: float = 1.0
    wing: float = 1.0
    ## Whether single lashes stand out at the outer corner. Without them, and with thin lids, a face looks like a man's.
    points: bool = True


@dataclass(frozen=True)
class BrowShape:
    ## From the inner end outward, and its thickness along that.
    line: tuple = ((-17.5, 26.6), (-8.0, 29.4), (4.0, 31.4), (15.0, 31.0), (25.5, 27.0))
    thick: tuple = (1.0, 2.6, 3.1, 2.2, 0.0)


@dataclass(frozen=True)
class MouthShape:
    ## Half its width, and how far its corners are raised when calm.
    wide: float = 9.3
    corners: float = 0.0


@dataclass(frozen=True)
class JawShape:
    """Changes the lower part of the head, and everything on it. Nothing here is the slender jaw of a young woman."""
    ## How much broader the jaw is, as a share, and the chin.
    broad: float = 0.0
    chin: float = 0.0
    ## Metres that the chin is longer.
    long: float = 0.0

    def shaped(self, points):
        """[points] are measured from the chin."""
        x, y, z = np.asarray(points, float).T
        wide = self.broad * np.exp(-((y - 0.020) / 0.020) ** 2) + self.chin * np.exp(-((y - 0.002) / 0.009) ** 2)
        low = np.clip((0.050 - y) / 0.050, 0, 1)
        front = np.clip((0.02 - z) / 0.06, 0, 1)
        return np.stack([x * (1 + wide), y - self.long * low * low * (3 - 2 * low) * front, z], axis=1)


@dataclass(frozen=True)
class FacePaint:
    """sRGB. [skin] is the palette's. The others are shades of these."""
    skin: tuple
    eyes: tuple
    ## Lashes, brows and pupils. A dark tone of the hair looks softer than black.
    ink: tuple = INK
    lips: tuple = (0.863, 0.498, 0.439)
    ## How much of a blush there is, and of the lips' colour.
    blush: float = 0.19
    painted_lips: float = 0.34


@dataclass(frozen=True)
class FaceLook:
    paint: FacePaint
    eye: EyeShape = field(default_factory=EyeShape)
    brow: BrowShape = field(default_factory=BrowShape)
    mouth: MouthShape = field(default_factory=MouthShape)
    jaw: JawShape = field(default_factory=JawShape)

    @property
    def middle(self):
        """Of her right eye, in metres from the chin."""
        return np.array(self.eye.middle)
