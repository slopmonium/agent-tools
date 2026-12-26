"""What a character's script says about it. See templates/characters in the skill for an example."""
from dataclasses import dataclass, field

from kit.body.beast import Beast
from kit.body.body import Body
from kit.body.build import Build


@dataclass(frozen=True)
class Character:
    palette: dict
    ## A function that gives all Pieces. It is called inside Blender's Python, but needs no Blender.
    pieces: object
    ## Another such function for what breaks off or falls away in a fight, None for most. It becomes a mesh of
    ## its own on the same skeleton, which a game can hide.
    shell: object = None
    ## A Beast for what walks on four legs.
    body: Body | Beast = Body()
    ## How strong or slight, at the same skeleton.
    build: Build = Build()
    ## Cloth and hair that swing, see parts.cloth.
    sheets: list = field(default_factory=list)
    ## None for empty hands.
    weapon: object = None
    ## A book or the like on the left palm, which can leave it. See body/companion.py.
    companion: object = None
    ## Whether what the left hand holds is strapped to the forearm too, like a shield. See moves/strapped.py.
    strapped: bool = False
    ## Whether hands are modelled open, by figure.body, or which of them is: "l" or "r". Others are
    ## fists around a handle, which have a hole when there is none. A hand that is ever empty is better
    ## modelled open.
    open_hands: object = False
    ## None if the game draws the face, or there is none.
    face: object = None
    ## A face.look.FaceLook if the face is modelled, with expressions. pieces() then leaves out head.head().
    modelled_face: object = None
    ## Moves that only follow another: {title: (the other, the frame it is cut at)}.
    follow_ups: dict = field(default_factory=dict)
