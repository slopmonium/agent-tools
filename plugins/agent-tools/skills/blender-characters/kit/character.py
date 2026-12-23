"""What a character's script says about it. See templates/characters in the skill for an example."""
from dataclasses import dataclass, field

from kit.body.body import Body


@dataclass(frozen=True)
class Character:
    palette: dict
    ## A function that gives all Pieces. It is called inside Blender's Python, but needs no Blender.
    pieces: object
    body: Body = Body()
    ## Cloth and hair that swing, see parts.cloth.
    sheets: list = field(default_factory=list)
    ## None for empty hands.
    weapon: object = None
    ## None if the game draws the face, or there is none.
    face: object = None
    ## Moves that only follow another: {title: (the other, the frame it is cut at)}.
    follow_ups: dict = field(default_factory=dict)
