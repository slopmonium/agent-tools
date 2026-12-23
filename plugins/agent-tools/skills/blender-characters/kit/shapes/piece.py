"""A part of a figure: a form, where it is measured from, and how it follows the joints."""
from dataclasses import dataclass, field
from typing import Callable

from kit.shapes.form import Form


@dataclass
class Piece:
    form: Form
    ## The place its coordinates start from. See body.standard.origins.
    origin: str
    ## A rule of body.skin.
    follow: Callable
    ## "soft", "plate" for flat faces that meet in smooth edges, "cut" for sharp ones.
    finish: str = "soft"
    ## The drawn face lies on it.
    face: bool = False
    ## Directions to shade it by instead of its own.
    normals: object = field(default=None, repr=False)
    ## A rule that gives rounder directions for points, which the piece's own lean toward. Many
    ## small parts then catch the light as one shape.
    rounded: Callable = None
    ## It is more than one limb, which are told apart by what moves each point.
    whole: bool = False

    def mirrored(self):
        def other(name):
            return name[:-1] + "l" if name.endswith("_r") else name

        def follow(points):
            return {other(joint): share for joint, share in self.follow(points * (-1, 1, 1)).items()}
        return Piece(self.form.mirrored(), other(self.origin), follow, self.finish, self.face)


def pair(*pieces):
    """Pieces for the right side, and the same for the left."""
    return [*pieces, *(piece.mirrored() for piece in pieces)]
