"""A wanderer with a sword: short hair, a scarf, a jacket and high boots."""
from kit.body.body import Body
from kit.body.skin import HEAD
from kit.body.weapon import Weapon
from kit.character import Character
from kit.parts import armour, cloth, figure, hair, hands, head, legs, weapons
from kit.parts.gaze import GAZES, Face
from kit.shapes.paint import palette, rgb
from kit.shapes.piece import Piece
from kit.body import standard

BODY = Body(bulk=0.95, size=0.97, head=1.04, shoulders=0.97, thigh=1.04, shin=1.05, hand=0.98)
TAILS = cloth.skirt_sheet(BODY.bulk, 0.62)

## How far down the hair begins: degrees from the front, and height above the chin.
HAIRLINE = [(0, 0.176), (25, 0.174), (45, 0.160), (58, 0.136), (66, 0.105), (74, 0.075), (84, 0.090), (97, 0.112), (112, 0.095), (126, 0.055), (145, 0.036), (180, 0.026)]
WHORL = (0.012, 0.232, 0.030)
## Locks from the root to the tip, by degrees, height and distance from the head, then how wide and how light.
LOCKS = [
    ([(10, 0.231, 0.004), (26, 0.212, 0.024), (44, 0.168, 0.026), (52, 0.104, 0.012)], 0.0245, 1.00),
    ([(8, 0.232, 0.006), (12, 0.210, 0.028), (22, 0.166, 0.028), (30, 0.112, 0.013)], 0.0225, 1.05),
    ([(4, 0.232, 0.006), (-4, 0.210, 0.029), (2, 0.164, 0.028), (12, 0.106, 0.012)], 0.0225, 0.96),
    ([(2, 0.231, 0.005), (-18, 0.211, 0.027), (-20, 0.168, 0.027), (-11, 0.110, 0.013)], 0.0220, 1.04),
    ([(0, 0.230, 0.004), (-32, 0.211, 0.024), (-40, 0.166, 0.026), (-34, 0.102, 0.013)], 0.0240, 0.98),
    ([(-4, 0.228, 0.002), (-46, 0.208, 0.020), (-60, 0.160, 0.024), (-60, 0.088, 0.012)], 0.0235, 1.03),
    ([(20, 0.228, 0.002), (52, 0.206, 0.020), (66, 0.156, 0.022), (68, 0.082, 0.011)], 0.0235, 0.97),
]


def _hair():
    form = hair.short(HAIRLINE, WHORL)
    for places, width, shade in LOCKS:
        form.merge(hair.lock(places, width, shade=shade, steps=9))
    for side in (-1, 1): # tufts behind the ears and in the neck, all of different lengths
        for degrees, top, tip, out in ((92, 0.200, 0.050, 0.020), (112, 0.205, 0.030, 0.026), (132, 0.205, 0.000, 0.026), (152, 0.200, -0.022, 0.024), (170, 0.195, -0.030 - 0.012 * side, 0.022)):
            middle = (top + tip) / 2
            form.merge(hair.lock([(degrees * side, top, 0.004), ((degrees + 3) * side, middle + 0.03, out), ((degrees + 6) * side, middle - 0.04, out * 0.8), ((degrees + 1) * side, tip, out * 0.9)], 0.030, shade=0.95 + 0.012 * (degrees % 5), steps=8))
    form.merge(hair.lock([(30, 0.232, 0.002), (60, 0.262, 0.020), (100, 0.258, 0.050)], 0.0085, shade=1.05, steps=6))
    return [Piece(head.placed(form), "head", HEAD, rounded=lambda points: hair.as_one(head.unplaced(points)))]


def _worn(place):
    """What the body is dressed in, or None where nobody sees it."""
    if place.part == "leg":
        return "under" if place.along > -0.66 else None
    if place.part == "trunk":
        return "under" if place.along < 0 else None
    if place.part == "arm":
        return "leather" if place.along < -0.42 else None
    return "leather" if place.part == "hand" else "skin"


def pieces():
    b, outline = BODY.bulk, standard.trunk(BODY.bulk)
    return [
        *head.head(), *_hair(), *figure.body(b, _worn, ease=legs.creased()), *hands.cuffs(b),
        *cloth.jacket(outline), *armour.sleeves(b), *cloth.scarf(), *cloth.skirt(b, TAILS, 0.62, opening=24),
        *cloth.belt(b), *legs.boots(b), *weapons.sword(),
    ]


CHARACTER = Character(
    body=BODY,
    palette=palette(skin=rgb("f0c6a6"), hair=rgb("8a4a38"), cloth=rgb("2f5d6b"), under=rgb("33333f"), metal=rgb("d9dde8"), trim=rgb("e0b768"), accent=rgb("d8553f")),
    pieces=pieces,
    sheets=[TAILS],
    weapon=Weapon(near=0.12, reach=0.86, thick=0.02, edges=2),
    face=Face(eyes=rgb("3f8f8a"), ink=rgb("4a2622"), gaze=GAZES["bright"]),
)
