"""Two ways to say where something is. Everything in the kit but the Blender file itself uses the
figure's own axes: metres, Y up, the figure looks along -Z and has its right hand at +X. In
Blender it looks along -Y with Z up."""
import numpy as np
from mathutils import Matrix

TURN = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) ## from the figure's axes to Blender's
BACK = TURN.inverted()


def to_blender(points):
    points = np.asarray(points, float)
    return np.stack([-points[..., 0], points[..., 2], points[..., 1]], axis=-1)
