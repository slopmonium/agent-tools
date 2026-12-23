"""Draws smooth curves with few keys through many measured values."""
import numpy as np


def fit(values, keys, tolerance):
    """Adds keys until the curve is within a tolerance of every value. [values] has a row for
    each frame, [keys] are the frames to start with. Gives the frames, sorted."""
    keys = sorted({0, len(values) - 1, *(min(key, len(values) - 1) for key in keys)})
    while True:
        gaps = np.linalg.norm(_drawn(values, keys) - values, axis=1)
        worst = int(np.argmax(gaps))
        if gaps[worst] <= tolerance or worst in keys:
            return keys
        keys = sorted([*keys, worst])


def write(action, path, group, values, keys):
    """Writes the columns of [values] as curves of a property, with keys at some frames."""
    into, out = _slopes(values)
    for column in range(values.shape[1]):
        curve = action.fcurves.new(path, index=column, action_group=group)
        curve.keyframe_points.add(len(keys))
        for index, frame in enumerate(keys):
            point = curve.keyframe_points[index]
            point.co = frame, values[frame, column]
            point.interpolation = "BEZIER"
            before = (frame - keys[index - 1]) / 3 if index > 0 else 1.0
            after = (keys[index + 1] - frame) / 3 if index + 1 < len(keys) else 1.0
            # A blow stops short, so its key has a corner. Everywhere else the curve is smooth.
            smooth = abs(into[frame, column] - out[frame, column]) < 0.004
            slope = (into[frame, column] + out[frame, column]) / 2
            left, right = (slope, slope) if smooth else (into[frame, column], out[frame, column])
            point.handle_left_type = point.handle_right_type = "ALIGNED" if smooth else "FREE"
            point.handle_left = frame - before, values[frame, column] - left * before
            point.handle_right = frame + after, values[frame, column] + right * after
        curve.update()


def _slopes(values):
    """How fast values change when a frame is reached and when it is left."""
    steps = np.diff(values, axis=0)
    into, out = np.concatenate([steps[:1], steps]), np.concatenate([steps, steps[-1:]])
    return into, out


def _drawn(values, keys):
    into, out = _slopes(values)
    result = np.empty_like(values)
    for low, high in zip(keys, keys[1:]):
        span = high - low
        t = (np.arange(span + 1) / span)[:, None]
        result[low:high + 1] = ((2 * t**3 - 3 * t**2 + 1) * values[low] + (t**3 - 2 * t**2 + t) * span * out[low]
                                + (3 * t**2 - 2 * t**3) * values[high] + (t**3 - t**2) * span * into[high])
    return result
