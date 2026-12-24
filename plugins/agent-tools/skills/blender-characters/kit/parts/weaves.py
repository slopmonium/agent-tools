"""Patterns woven into the borders of cloth, as lists of polygons. Every part that takes an emblem
takes them: lay the middle on the border, as wide as half the cloth and as high as half the border."""


def diamonds(count, wide=0.62, reach=1.0):
    """A row of them, with a small one between two. It is [reach] times as long, for parts that lay
    an emblem only over a piece of their width."""
    step = 2.0 / count
    result = []
    for number in range(count):
        at = -1 + step * (number + 0.5)
        result.append(_diamond(at, step * 0.5 * wide, 1.0))
        if number:
            result.append(_diamond(at - step / 2, step * 0.5 * wide * 0.42, 0.42))
    return [[(x * reach, y) for x, y in polygon] for polygon in result]


def _diamond(at, wide, high):
    return [(at - wide, 0), (at, -high), (at + wide, 0), (at, high)]
