"""Keeps a flat net from folding over itself when some of its points were moved."""
import numpy as np

ROUNDS = 60
THIN = 0.10 ## share of its first area below which a triangle counts as folded
_TURN = np.linspace(0, 2 * np.pi, 16, endpoint=False)
STEPS = np.concatenate([[[0.0, 0.0]], *(np.stack([np.cos(_TURN), np.sin(_TURN)], 1) * far for far in (0.02, 0.06, 0.15, 0.4))])


class Untangler:
    """Knows the net at rest, and moves points of folded triangles to where their triangles have most room."""

    def __init__(self, places, faces, held):
        """[held] says which points have to stay where they are put."""
        self._faces = np.array(faces)
        self._rest = _areas(*_corners(places, self._faces))
        self._held = held
        self._around = [np.where((self._faces == point).any(1))[0] for point in range(len(places))]

    def smoothed(self, places):
        places = places.copy()
        for _round in range(ROUNDS):
            folded = np.where(self._room(places, slice(None)) < THIN)[0]
            loose = [point for point in np.unique(self._faces[folded]) if not self._held[point]]
            if not loose:
                break
            for point in loose:
                places[point] = self._roomiest(places, point)
        return places

    def _room(self, places, which):
        return _areas(*_corners(places, self._faces[which])) / self._rest[which]

    def _roomiest(self, places, point):
        """The best of some places around: the one whose narrowest triangle is widest."""
        around = self._around[point]
        faces = self._faces[around]
        corners = _corners(places, faces)
        size = np.ptp(places[faces.ravel()], axis=0).max()
        tried = places[point] + STEPS * size
        moved = [np.where((faces[:, i] == point)[None, :, None], tried[:, None], corners[i][None]) for i in range(3)]
        return tried[np.argmax((_areas(*moved) / self._rest[around]).min(1))]


def _corners(places, faces):
    return [places[faces[:, i]] for i in range(3)]


def _areas(a, b, c):
    """Signed, so that a triangle that was turned over counts less than none."""
    return ((b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])) / 2
