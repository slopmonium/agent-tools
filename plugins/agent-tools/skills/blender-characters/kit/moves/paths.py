"""Finds the best way through a move when every frame has a grid of choices."""
import numpy as np


def best(cost, axes, smooth):
    """[cost] has a row for each frame and then one axis for each kind of choice. [axes] are the
    values along those, in steps that count alike, and [smooth] is what a step from one frame
    to the next costs. Gives the values to take in each frame, as places along the axes."""
    grid = cost.shape[1:]
    so_far, came = cost[0], []
    for frame in cost[1:]: # the cheapest way to get to each choice, one axis after another
        steps = []
        for axis, values in enumerate(axes):
            apart = smooth * (values[:, None] - values) ** 2
            total = np.moveaxis(so_far, axis, 0)[:, None] + apart.reshape(apart.shape + (1,) * (len(axes) - 1))
            steps.append(np.moveaxis(total.argmin(axis=0), 0, axis))
            so_far = np.moveaxis(total.min(axis=0), 0, axis)
        came.append(steps)
        so_far = so_far + frame
    at = [list(np.unravel_index(so_far.argmin(), grid))]
    for steps in reversed(came):
        before = list(at[-1])
        for axis in reversed(range(len(axes))):
            before[axis] = int(steps[axis][tuple(before)])
        at.append(before)
    return np.array(at[::-1])


def through(cost, choices, axes, smooth, loops=False):
    """The best way as values out of [choices], one row for each kind, and softened. In a loop it ends
    where it begins: it is looked for in three rounds after each other, and the middle one is taken."""
    around = len(cost) - 1
    at = best(np.concatenate([cost[:-1]] * 3 + [cost[-1:]]) if loops else cost, axes, smooth)
    values = softened(np.stack([values[at[:, kind]] for kind, values in enumerate(choices)], axis=1))
    if not loops:
        return values
    values = values[around:2 * around + 1]
    return values + (values[0] - values[-1]) * np.linspace(0, 1, len(values))[:, None]


def staying(axes, weights):
    """What it costs to be away from zero."""
    return sum(weight * values.reshape([-1 if each == axis else 1 for each in range(len(axes))]) ** 2 for axis, (values, weight) in enumerate(zip(axes, weights)))


def softened(values):
    """The steps between choices are coarse, so they are smoothed over a few frames."""
    if len(values) < 5:
        return values
    weights = np.array([1, 3, 5, 7, 8, 7, 5, 3, 1]) / 40
    padded = np.pad(values, ((4, 4), (0, 0)), mode="edge")
    return sum(weight * padded[i:i + len(values)] for i, weight in enumerate(weights))


def apart(a, b, c, d, points=7):
    """The shortest distance between lines from a to b and from c to d."""
    along = np.linspace(0, 1, points)[:, None]
    places = a[..., None, :] + (b - a)[..., None, :] * along
    way = (d - c)[..., None, :]
    share = np.clip(((places - c[..., None, :]) * way).sum(-1) / np.maximum((way**2).sum(-1), 1e-9), 0, 1)
    return np.linalg.norm(places - c[..., None, :] - way * share[..., None], axis=-1).min(axis=-1)
