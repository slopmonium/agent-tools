"""What Element Combat System decides about its characters. Everything else is in kit/, which stays
as it is so that it can be updated."""
from kit.project import Project

## FigurePaint in the game: the alpha of a vertex colour says what a surface is made of.
KINDS = {"skin": 0.8, "hair": 0.6, "metal": 0.4, "trim": 0.4, "blade": 0.4, "accent": 0.2, "lining": 0.2, "glow": 0.0}
CLOTH = 1.0
## Stuffs the game tints in the colour of the emblem hold only a brightness.
TINTED = {"accent": (0.84,) * 3, "lining": (0.50,) * 3, "glow": (0.95,) * 3}


def paint():
    from kit.output.paints import OneMaterial
    return OneMaterial(KINDS, CLOTH)


PROJECT = Project(root="../..", files="art/figures", exports="assets/figures", fps=60, front="-Z", paint=paint)
