"""One move as a table: what every control does in every frame. Tools change moves through this,
so that they need to know nothing about curves and keys."""
import bpy
import numpy as np

from kit.moves import curves
from kit.moves.carry import BLOW
from kit.rig.controls import HOLDERS, path as where

PLACE, ANGLE = 0.0015, 0.004 ## how far curves may be off: metres, and about half a degree


class Sheet:
    def __init__(self, rig, action):
        self.rig, self.action = rig, action
        self.first, self.last = (int(end) for end in action.frame_range)
        self.loops = bool(action.get("loop", False))
        self.blows = sorted(marker.frame for marker in action.pose_markers if marker.name == BLOW)
        ends = [int(end) - self.first for end in action.get("planted", ())]
        self.planted = [row for begin, end in zip(ends[::2], ends[1::2]) for row in range(begin, end + 1)] ## rows
        self._curves, self._values = {}, {}
        for curve in action.fcurves:
            self._curves.setdefault(curve.data_path, []).append(curve)
        frames = range(self.first, self.last + 1)
        for path, group in self._curves.items():
            group.sort(key=lambda curve: curve.array_index)
            self._values[path] = np.array([[curve.evaluate(frame) for curve in group] for frame in frames])

    def controls(self):
        """Every control and kind of value the move says something about."""
        result = []
        for path in self._values:
            bone, kind = path[len('pose.bones["'):].split('"]', 1)
            result.append((bone, kind.strip('.[]"')))
        return result

    def __len__(self):
        return self.last - self.first + 1

    def values(self, bone, kind):
        """A row for each frame. Change it in place, then call write."""
        return self._values[self.path(bone, kind)]

    def show(self, row):
        """Puts the skeleton into a frame. The action must not be playing meanwhile."""
        for path, values in self._values.items():
            value = values[row]
            bone, kind = path[len('pose.bones["'):].split('"]', 1)
            kind = kind.strip('.[]"')
            if kind in HOLDERS:
                self.rig.pose.bones[bone][kind] = float(value[0])
            else:
                setattr(self.rig.pose.bones[bone], kind, value)

    def write(self, bone, kind):
        """Draws the curves of a control again, with a key wherever it had one."""
        path = self.path(bone, kind)
        values, old = self._values[path], self._curves[path]
        if kind == "rotation_quaternion":
            values /= np.linalg.norm(values, axis=1)[:, None]
            for row in range(1, len(values)): # both signs mean the same turn
                if np.dot(values[row], values[row - 1]) < 0:
                    values[row] *= -1
        keys = {int(round(point.co.x)) - self.first for curve in old for point in curve.keyframe_points}
        for curve in old:
            self.action.fcurves.remove(curve)
        keys = curves.fit(values, keys | {blow - self.first for blow in self.blows}, ANGLE if kind == "rotation_quaternion" else PLACE)
        curves.write(self.action, path, bone, values, keys)
        self._curves[path] = [curve for curve in self.action.fcurves if curve.data_path == path]

    @staticmethod
    def path(bone, kind):
        return where(bone, kind)


class at_rest:
    """While this is open, sheets can show frames, and quickly: no action plays and nothing is drawn."""

    def __init__(self, rig):
        self.rig, self.meshes = rig, [child for child in rig.children if child.type == "MESH"]

    def __enter__(self):
        self.was = self.rig.animation_data.action
        self.rig.animation_data.action = None
        for mesh in self.meshes:
            mesh.hide_viewport = True

    def __exit__(self, *_trouble):
        for mesh in self.meshes:
            mesh.hide_viewport = False
        self.rig.animation_data.action = self.was


def placed(rig, names):
    """Where bones are, as 4x4 arrays, after the pose was changed."""
    bpy.context.view_layer.update()
    return [np.array(rig.pose.bones[name].matrix) for name in names]
