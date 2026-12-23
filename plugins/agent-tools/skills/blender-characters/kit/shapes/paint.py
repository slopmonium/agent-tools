"""What surfaces are made of. Parts ask for these by name, a character says how they look."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Stuff:
    color: tuple ## sRGB, 0 to 1
    rough: float = 0.75
    metal: float = 0.0
    glow: float = 0.0
    ## Another Stuff that it can turn into from point to point, such as the dyed tips of hair. See Form.second.
    second: object = None


WHITE, BLACK = (1.0,) * 3, (0.0,) * 3


def rgb(code):
    return tuple(int(code[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mixed(one, two, share):
    return tuple(a + (b - a) * share for a, b in zip(one, two))


def _made(stuff):
    return stuff if isinstance(stuff, Stuff) else Stuff(stuff)


def palette(skin, hair, cloth, under, metal, trim, accent, lining=None, glow=None, **more):
    """[cloth] is the main garment and [under] what is worn below it. [trim] borders things and
    [accent] is the one colour that catches the eye. More stuffs can be given by name, as colours
    or as Stuff, and replace these."""
    result = {
        "skin": _made(skin), "hair": _made(hair), "metal": Stuff(metal, 0.35, 0.35), "trim": Stuff(trim, 0.35, 0.35), "blade": Stuff(mixed(metal, WHITE, 0.15), 0.35, 0.35),
        "cloth": Stuff(cloth), "under": Stuff(mixed(under, WHITE, 0.06)), "leather": Stuff(mixed(under, rgb("7a5240"), 0.45)), "sole": Stuff(mixed(under, BLACK, 0.55)),
        "accent": Stuff(accent), "lining": Stuff(lining or mixed(accent, BLACK, 0.4)), "glow": Stuff(glow or accent, glow=0.8),
    }
    return result | {name: _made(stuff) for name, stuff in more.items()}
