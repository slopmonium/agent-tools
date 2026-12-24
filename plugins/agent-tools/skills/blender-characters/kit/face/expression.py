"""What a face can do, in numbers. A face is built once for each expression with the same points,
and the differences become the shape keys of the model."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Expression:
    ## Lids: how far they are closed, how far the upper one hangs, and how far the lower is raised.
    closed: float = 0.0
    droop: float = 0.0
    raised: float = 0.0
    ## Whether the closed line bends up, as in a laugh, instead of down.
    laughing: float = 0.0
    ## Metres that the brow's inner and outer end move up, and its inner end toward the nose.
    brow_in: float = 0.0
    brow_out: float = 0.0
    knit: float = 0.0
    ## Metres that the corners of the mouth move up and out, and how far it opens.
    corners: float = 0.0
    wide: float = 0.0
    open: float = 0.0
    ## Metres the irises move, to her right and up, and their size.
    look: tuple = (0.0, 0.0)
    iris: float = 1.0


CALM = Expression()
EXPRESSIONS = {
    "blink": replace(CALM, closed=1.0),
    "determined": replace(CALM, droop=0.45, raised=0.30, brow_in=-0.0074, brow_out=0.0016, knit=0.0030, corners=-0.0006),
    "smile": replace(CALM, raised=0.22, brow_in=0.0022, brow_out=0.0008, corners=0.0030, wide=0.0016),
    "joy": replace(CALM, closed=1.0, laughing=1.0, brow_in=0.0044, brow_out=0.0024, corners=0.0036, wide=0.0024, open=0.0075),
    "grin": replace(CALM, droop=0.40, raised=0.42, brow_in=-0.0050, brow_out=0.0042, knit=0.0016, corners=0.0068, wide=0.0054, open=0.0050),
    "surprised": replace(CALM, droop=-1.35, raised=-0.22, brow_in=0.0088, brow_out=0.0066, wide=-0.0030, corners=-0.0026, open=0.0100, iris=0.80),
    "breath": replace(CALM, closed=1.0, brow_in=0.0030, brow_out=0.0006, corners=-0.0004, wide=-0.0052, open=0.0042),
    "speak": replace(CALM, open=0.0048, wide=-0.0010),
}
