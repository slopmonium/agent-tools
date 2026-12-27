"""Shows what a figure and its moves look like, without a game."""
import bpy
import numpy as np

from kit.output import pictures
from kit.output.camera import Camera
from kit.output.stance import height, length, stand
from kit.rig import record

TALL = 1.45 ## of the figure's height in the height of a picture
LONG = 1.18 ## of its length in the width of a picture, where that is more
LEAPING = 1.42 ## the same in a move, which may go ahead by a part of it
CLOSE = 0.34 ## metres of a picture of the face


def look(path, views=("front", "half", "left", "back"), move=None, size=420, shell=True):
    """The figure from several sides, once with plain colours and once with light on its shape.
    Without a move it stands as it was modelled."""
    upright = height(record.rig()) > length(record.rig())
    camera = _camera(size, round(size * (1.35 if upright else 0.90)), 1.25, shell=shell)
    if move:
        _show(camera, move, 0)
    else:
        stand(camera.rig, weapon=True)
    rows = []
    for lit in (False, True):
        camera.light(lit)
        rows.append([camera.take(view) for view in views])
    return pictures.sheet(rows, path)


def moves(path, titles, count=8, views=("half", "backhalf"), size=260, shell=True):
    """Frames of each move in a row for each view, a blow always among them."""
    camera, rows, names = _camera(size, size, TALL, LEAPING, shell), [], []
    camera.light(True)
    for title in titles:
        action, chosen = bpy.data.actions[title], _frames(title, count)
        for view in views:
            row = []
            for frame in chosen:
                _show(camera, title, frame)
                row.append(camera.take(view, 8))
            rows.append(row)
            names.append(f"{title} {view} | frames {', '.join(map(str, chosen))} of {int(action.frame_range[1])}")
    return pictures.sheet(rows, path, names)


def faces(path, views=("front", "half", "left"), size=420):
    """The modelled face, calm and with each expression. A row for each view."""
    camera = _camera(size, size, TALL)
    stand(camera.rig, weapon=False)
    camera.close_on(camera.rig.data.bones["head"], CLOSE)
    keys = camera.face.data.shape_keys.key_blocks
    rows = [[] for _view in views]
    for shown in keys: # the first is the calm face
        for key in keys[1:]:
            key.value = float(key == shown)
        for row, view in zip(rows, views):
            row.append(camera.take(view))
    return pictures.sheet(rows, path, [f"{view} | calm, {', '.join(key.name for key in keys[1:])}" for view in views])


def film(path, titles, views=("half", "backhalf"), size=420, rate=30, pace=1.0, shell=True):
    """The moves one after another. [pace] 0.5 shows them at half speed."""
    camera, frames, names = _camera(size, size, TALL, LEAPING, shell), [], []
    camera.light(True)
    fps = bpy.context.scene.render.fps
    for title in titles:
        first, last = bpy.data.actions[title].frame_range
        for frame in np.arange(first, last + 0.01, fps * pace / rate):
            _show(camera, title, frame)
            frames.append(pictures.beside([camera.take(view, 8) for view in views]))
            names.append(title if pace == 1.0 else f"{title} | {pace:g} of its speed")
    return pictures.film(frames, path, 1 / rate, names)


def _camera(width, high, share, long=LONG, shell=True):
    rig = record.rig()
    metres = max(height(rig) * share, length(rig) * long * high / width)
    # Something long needs more height than it fills, and most of that is wanted above it.
    return Camera(width, high, metres, max(height(rig) * 0.55, metres * 0.44), shell=shell)


def _show(camera, title, frame):
    camera.rig.animation_data.action = bpy.data.actions[title]
    camera.scene.frame_set(int(frame), subframe=float(frame) % 1.0)


def _frames(title, count):
    action = bpy.data.actions[title]
    first, last = (int(end) for end in action.frame_range)
    chosen = {round(frame) for frame in np.linspace(first, last, count)}
    for blow in {marker.frame for marker in action.pose_markers}:
        others = chosen - {marker.frame for marker in action.pose_markers} - {first, last}
        if blow not in chosen and others:
            chosen.remove(min(others, key=lambda frame: abs(frame - blow)))
        chosen.add(blow)
    return sorted(chosen)
