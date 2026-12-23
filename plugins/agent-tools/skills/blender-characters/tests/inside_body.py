"""Run inside Blender by test_blender.py: is the body one closed skin that bends well?"""
import collections
import sys

sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import numpy as np

from kit.parts import figure

## The widest jump there may be between two neighbours in what they follow, 2 being nothing in common.
## Around the shoulders a larger one shows as a kink when the arm is raised: at 0.99 it did, at 0.78 not.
LARGEST_JUMP = 0.88


def _check(bulk, hands):
    piece, *more = figure.body(bulk, hands=hands)
    assert not more, "the body is more than one piece"
    form = piece.form
    ways = collections.Counter((a, b) for face in form.faces for a, b in zip(face, face[1:] + face[:1]))
    assert all(len(face) == 4 for face in form.faces), "a face without four sides"
    assert max(ways.values()) == 1, "neighbouring faces are wound against each other"
    _check_openings({a: b for a, b in ways if (b, a) not in ways}, form.points)
    _check_connected(ways, len(form.points))
    met = collections.Counter(point for edge in {tuple(sorted(way)) for way in ways} for point in edge)
    regular = sum(count == 4 for count in met.values()) / len(met)
    assert regular > 0.95 and max(met.values()) <= 6, f"only {regular:.0%} of the points join four edges"
    _check_weights(piece.follow(form.points), ways, form.points)


def _check_openings(rim, points):
    """Only the neck, inside the head, and the ankles, inside the shoes."""
    openings = 0
    while rim:
        openings += 1
        start = at = next(iter(rim))
        heights = []
        while at in rim:
            heights.append(points[at][1])
            at = rim.pop(at)
        assert at == start, "an open edge that is no loop"
        assert np.ptp(heights) < 0.06, "a tear in the skin"
    assert openings == 3, f"{openings} openings instead of 3"


def _check_connected(ways, count):
    beside = collections.defaultdict(list)
    for a, b in ways:
        beside[a].append(b)
        beside[b].append(a)
    seen, left = {0}, [0]
    while left:
        for other in beside[left.pop()]:
            if other not in seen:
                seen.add(other)
                left.append(other)
    assert len(seen) == count, "a part is not joined to the rest"


def _check_weights(shares, ways, points):
    table = np.stack(list(shares.values()), axis=1)
    assert np.allclose(table.sum(1), 1, atol=1e-4), "weights that do not add up"
    assert (table > 1e-6).sum(1).max() <= 4, "more joints for a point than engines take"
    first, second = np.array(list(ways)).T
    top = points[:, 1].max()
    aside = np.abs(points[first][:, 0])
    shoulders = (points[first][:, 1] > top - 0.22) & (aside > 0.045) & (aside < 0.24)
    jump = np.abs(table[first] - table[second]).sum(1)[shoulders].max()
    print(f"largest jump around the shoulders: {jump:.2f}")
    assert jump < LARGEST_JUMP, f"weights jump by {jump:.2f} between neighbours"


for bulk in (0.92, 1.0, 1.1):
    for hands in (("fist", "open"), ("open", "fist")):
        _check(bulk, hands)
print("the body holds together")
