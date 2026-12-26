"""Run inside Blender by test_blender.py: is hair that is combed to a knot one calm surface?"""
import sys

sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import numpy as np

from kit.parts import hair

KNOT = (0.0, 0.196, 0.124)
LEVEL = [(0, 0.178), (45, 0.162), (58, 0.142), (80, 0.119), (97, 0.112), (112, 0.092), (126, 0.060), (145, 0.036), (180, 0.026)]
## Reaches far down in front of the ears.
DIPPED = [(0, 0.178), (45, 0.162), (58, 0.136), (74, 0.075), (84, 0.090), (97, 0.112), (112, 0.095), (126, 0.055), (180, 0.026)]


def _check_folds():
    assert len(hair.folds(LEVEL, KNOT)) == 0, "a level hairline folds"
    folded = hair.folds(DIPPED, KNOT)
    assert len(folded) > 5 and folded.min() >= 74 and folded.max() <= 97, f"the dip in front of the ears was found at {folded}"


def _check_calm():
    """One surface that keeps to the height it was given, without dark grooves."""
    form = hair.drawn_back(LEVEL, KNOT, relief=0.002, groove=0.15, volume=0.007)
    points = np.array(form.points)
    out = points - hair.MIDDLE
    lift = np.linalg.norm(out, axis=1) * (1 - 1 / np.linalg.norm(out / hair.ROUND, axis=1))
    assert lift.min() > 0 and lift.max() < 0.0135, f"stands {lift.min():.4f} to {lift.max():.4f} off the head"
    assert min(form.shade) >= 0.85 and max(form.shade) <= 1.0, "dark grooves"
    ways = {(a, b) for face in form.faces for a, b in zip(face, face[1:] + face[:1])}
    beside = {}
    for a, b in ways:
        beside.setdefault(a, set()).add(b)
        beside.setdefault(b, set()).add(a)
    seen, left = {0}, [0]
    while left:
        fresh = beside[left.pop()] - seen
        seen |= fresh
        left += fresh
    assert len(seen) == len(points), "more than one piece"


_check_folds()
_check_calm()
