"""Solves large equations in which every frame only depends on the two before and after it.

Written out in full they have a side of frames times knobs, thousands for a long move, and take
seconds each. Taken two frames at a time, every pair touches only its neighbours."""
import numpy as np


def solve(even, own, wanted):
    """What x solves (kron(even, 1) + own) x = wanted. [even] couples the frames (n x n), [own] is what
    each frame has for itself (n x k x k), and [wanted] and x are n x k."""
    count, knobs = wanted.shape
    if not _is_chain(even):
        return _in_full(even, own, wanted)
    if count % 2: # a last frame of its own that changes nothing
        even = np.pad(even, (0, 1))
        own, wanted = np.concatenate([own, np.eye(knobs)[None]]), np.vstack([wanted, np.zeros(knobs)])
    size, one = 2 * knobs, np.eye(knobs)
    middles, sides, goals = [], [], []
    for at in range(0, len(even), 2):
        middle, goal = np.kron(even[at:at + 2, at:at + 2], one), wanted[at:at + 2].ravel()
        middle[:knobs, :knobs] += own[at]
        middle[knobs:, knobs:] += own[at + 1]
        if middles: # take out what the pair before has to do with this one
            side = np.kron(even[at - 2:at, at:at + 2], one)
            done = np.linalg.solve(middles[-1], np.column_stack([side, goals[-1]]))
            middle, goal = middle - side.T @ done[:, :size], goal - side.T @ done[:, size]
            sides.append(side)
        middles.append(middle)
        goals.append(goal)
    found = [np.linalg.solve(middles[-1], goals[-1])]
    for middle, side, goal in zip(reversed(middles[:-1]), reversed(sides), reversed(goals[:-1])):
        found.append(np.linalg.solve(middle, goal - side @ found[-1]))
    return np.concatenate(found[::-1]).reshape(-1, knobs)[:count]


def _is_chain(even):
    """Whether nothing couples frames further apart than two, as the ends of a loop are."""
    return not np.triu(even, 3).any()


def _in_full(even, own, wanted):
    count, knobs = wanted.shape
    matrix = np.kron(even, np.eye(knobs))
    for row, block in enumerate(own):
        part = slice(row * knobs, (row + 1) * knobs)
        matrix[part, part] += block
    return np.linalg.solve(matrix, wanted.ravel()).reshape(count, knobs)
