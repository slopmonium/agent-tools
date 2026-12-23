"""The whole modelled face, for one expression."""
from kit.face import ears, eyes, mouth
from kit.face.expression import CALM
from kit.face.paint import Shades
from kit.face.part import joined
from kit.face.skin import Skin


class Face:
    """Gives the same points in the same order for every expression."""

    def __init__(self, look):
        self._look, self._shades = look, Shades(look.paint)
        self._skin = Skin(look, self._shades)

    def shaped(self, face=CALM):
        look, shades = self._look, self._shades
        ear, around = ears.ear(shades), eyes.surroundings(look, shades, face)
        return joined([
            *self._skin.shaped(face), ear, ear.mirrored(), *mouth.mouth(look, shades, face),
            *around, *(part.mirrored() for part in around),
            *eyes.eye(look, shades, face, 1), *(part.mirrored() for part in eyes.eye(look, shades, face, -1)),
        ])
