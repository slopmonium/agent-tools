"""What a face is painted with, in shades of a FacePaint. sRGB. A colour here is what the light
shows, before any shade."""
import numpy as np

from kit.face.part import mix, smooth
from kit.shapes.form import bump
from kit.shapes.paint import rgb

WHITE, WHITE_SHADE = np.array(rgb("f7f2f5")), np.array(rgb("c4bdd4"))
LIP_LINE, MOUTH, MOUTH_DEEP = np.array(rgb("7c3b3a")), np.array(rgb("8c3a40")), np.array(rgb("5a2028"))
TEETH, TONGUE = np.array(rgb("f4ecec")), np.array(rgb("d0686a"))
GLINT = np.array(rgb("ffffff"))


class Shades:
    """All colours of one face. Those of the skin get redder where they get darker."""

    def __init__(self, paint):
        self.look = paint
        self.skin, self.ink = np.array(paint.skin), np.array(paint.ink)
        self.rose, self.warm = self.skin * (1.0, 0.79, 0.84), self.skin * (0.89, 0.76, 0.76)
        self.crease, self.waterline = self.skin * (0.82, 0.71, 0.70), self.skin * (0.96, 0.92, 0.95)
        self.lash_soft = mix(self.ink, self.warm, 0.28)
        # As the drawn eyes of the game have it: darkest under the lid, brightest at the bottom.
        self.iris_top, self.iris, self.iris_low = (_lit(paint.eyes, light) for light in (0.40, 1.05, 1.75))
        self.iris_rim = _lit(paint.eyes, 0.28)

    def on_skin(self, look, places):
        """For places seen from the front. Behind the ears it is plain."""
        x, y = np.abs(places[:, 0]), places[:, 1]
        paint = np.tile(self.skin, (len(places), 1))
        cheek = smooth(0.0290, 0.0, np.hypot(x - 0.0465, (y - 0.0600) * 1.25))
        paint = mix(paint, self.rose, cheek * self.look.blush)
        eye = look.middle
        above = bump(x, eye[0] + 0.002, 0.016) * smooth(eye[1] + 0.002, eye[1] + 0.010, y) * smooth(eye[1] + 0.021, eye[1] + 0.013, y)
        paint = mix(paint, self.warm, above * 0.15)
        across = np.sqrt(np.clip(1 - (x / (look.mouth.wide * 0.00088)) ** 2, 0, 1)) # lips end in points
        lower = across * smooth(1.0, 0.45, np.abs(y - 0.0281) / (0.0001 + 0.0033 * across))
        upper = across * smooth(1.0, 0.45, np.abs(y - 0.0315) / (0.0001 + 0.0022 * across))
        paint = mix(paint, self.look.lips, (lower + upper * 0.6) * self.look.painted_lips)
        nose = bump(x, 0, 0.0045) * smooth(0.0515, 0.0480, y) * smooth(0.0430, 0.0470, y)
        return mix(paint, self.warm, nose * 0.32)


def _lit(color, light):
    """A colour with more or less light on it."""
    return np.clip(np.array(color) ** 2.2 * light, 0, 1) ** (1 / 2.2)
