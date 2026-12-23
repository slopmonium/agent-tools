"""Books that lie open on the left palm, see body/companion.py. The spine runs from the wrist to the
fingers and the pages face up."""
import numpy as np

from kit.body.companion import ITEM, Companion
from kit.body.skin import rigid, smooth
from kit.shapes.form import RIBBON, Form, curve, sweep
from kit.shapes.patch import Pattern, wrap
from kit.shapes.piece import Piece

LOW = 0.022 ## how high the spine lies above the middle of the hand
NEAR, LONG = 0.055, 0.280 ## how far it reaches back over the wrist, and how long the covers are
LEAN = 15.0 ## degrees that each half rises from the spine
THICK = 0.026 ## of the pages of one half
BEND = 0.018 ## how far from the middle the halves fold
LEAVES = 5

## For the character of whoever carries a tome.
COMPANION = Companion(spine=LOW - 0.004, apart=BEND, shut=90 - LEAN, leaves=LEAVES, over=180 - 2 * LEAN - 8)


def tome(wide=0.185):
    """With gold corners and edges, lines that shine, a ribbon, and leaves that
    turn. They wait unseen just under the page."""
    rise = np.tan(np.radians(LEAN))
    pieces = [_cover(wide, rise), _ribbon()]
    for side, half in ((-1, f"{ITEM}_left"), (1, f"{ITEM}_right")):
        pieces.append(_piece(_pages(side, wide * 0.93, rise), rigid(half)))
        plates = Form()
        for end in (0.0, 1.0):
            at = np.array([side * (wide - 0.020), LOW - 0.010 + (wide - 0.020) * rise + 0.001, NEAR - end * LONG + (0.020 if end else -0.020)])
            plates.merge(_corner(at, side, 1 if end else -1, rise))
        pieces.append(_piece(plates, rigid(half), "plate"))
    return pieces + [_piece(_leaf(wide * 0.92, rise, 0.985 + 0.012 * (index % 3)), rigid(name)) for index, name in enumerate(COMPANION.leaf_names())]


def _piece(form, follow, finish="soft"):
    """It is drawn as a reader sees it, right to +X and the top to -Z, and then laid on the palm."""
    x, y, z = form.points.T
    form.points = np.stack([-z, y, x], axis=-1)
    return Piece(form, "grip_l", follow, finish)


def _cover(wide, rise):
    def surface(across, along):
        out = np.abs(across)
        return np.stack([across * wide, LOW - 0.010 + out * wide * rise - 0.008 * np.exp(-(out / 0.09) ** 2), NEAR - along * LONG], axis=-1)

    def edged(u, v):
        return "trim" if abs(u) > 0.965 or v < 0.022 or v > 0.978 or 0.10 < abs(u) < 0.13 else "accent"
    form = wrap(Pattern(np.array([-1, -0.965, -0.6, -0.3, -0.13, -0.10, -0.05, 0, 0.05, 0.10, 0.13, 0.3, 0.6, 0.965, 1]), np.array([0, 0.022, 0.35, 0.65, 0.978, 1]), edged), surface, 0.007, "lining")
    return _piece(form, _folded)


def _folded(points):
    """The back stays, the covers go with the halves."""
    middle = points[:, 2] - np.mean([points[:, 2].min(), points[:, 2].max()])
    right, left = smooth(BEND * 0.6, BEND * 1.4, middle), smooth(BEND * 0.6, BEND * 1.4, -middle)
    return {ITEM: 1 - right - left, f"{ITEM}_right": right, f"{ITEM}_left": left}


def _ribbon():
    path = curve([(0.000, LOW + 0.012, NEAR - LONG + 0.03), (0.001, LOW + 0.012, NEAR - 0.06), (0.002, LOW + 0.004, NEAR + 0.012), (0.004, LOW - 0.022, NEAR + 0.026), (0.000, LOW - 0.062, NEAR + 0.028)], 13)
    return _piece(sweep(path, 0.0085, "accent", lambda p: (0.1, 1, 0) if p[2] < NEAR else (0, 0, 1), 0.12, RIBBON, 0.95), rigid(ITEM))


def _pages(side, wide, rise):
    """One half of the open block: it curves up from the spine and thins toward the edge."""
    def top(out):
        return LOW + out * wide * rise + THICK * (0.30 + 0.95 * np.sin(np.clip(out * 1.9, 0, np.pi * 0.62)) * (1 - 0.35 * out))

    def leaf(across, along):
        return np.stack([side * across * wide, top(across), NEAR - 0.014 - along * (LONG - 0.028)], axis=-1)
    us, vs = np.linspace(0.0, 1, 9), np.linspace(0, 1, 5)
    form = wrap(Pattern(us, vs, "page"), leaf)
    # The three open sides of the block, darker so that it reads as many leaves.
    def rim(points, outward):
        lower = points.copy()
        lower[:, 1] = LOW - 0.006 + np.abs(points[:, 0]) * rise
        n = len(points)
        faces = [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)]
        corners = np.vstack([points, lower])
        way = np.cross(corners[1] - corners[0], corners[n] - corners[0])
        return Form().add(corners, faces if way @ np.asarray(outward) > 0 else [face[::-1] for face in faces], "page", 0.80)
    form.merge(rim(leaf(us, np.zeros(9)), (0, 0, 1)), rim(leaf(us, np.ones(9)), (0, 0, -1)), rim(leaf(np.ones(5), vs), (side, 0, 0)))
    for row in range(7):
        length = (0.62, 0.70, 0.55, 0.70, 0.66, 0.70, 0.38)[row]
        def line(across, along):
            share = 0.17 + across * length
            at = leaf(share, np.full(np.shape(share), 0.14 + row * 0.118 + 0.030 * along))
            return at + (0, 0.0016, 0)
        form.merge(wrap(Pattern(np.linspace(0, 1, 5), np.array([0.0, 1.0]), "glow" if row in (0, 3) else "ink"), line))
    return form


def _leaf(wide, rise, size):
    """A single sheet, a little bent, seen from both sides."""
    def surface(across, along):
        out = across * wide * size
        bow = 0.007 * np.sin(across * np.pi) - 0.004 * across**3
        return np.stack([0.002 + out, LOW - 0.001 + out * (rise + 0.06) + bow, NEAR - 0.018 - along * (LONG - 0.036)], axis=-1)
    return wrap(Pattern(np.linspace(0, 1, 7), np.linspace(0, 1, 3), "page"), surface, 0.0012, "page")


def _corner(at, side, end, rise):
    """A gold plate around a corner of the cover."""
    def surface(across, along):
        return np.stack([at[0] + side * (across - 0.5) * 0.052, at[1] + (across - 0.5) * 0.052 * rise + 0.0035, at[2] - end * (along - 0.5) * 0.052], axis=-1)
    pattern = Pattern(np.linspace(0, 1, 5), np.linspace(0, 1, 5), "trim")
    form = wrap(pattern, surface, 0.013)
    keep = [i for i, face in enumerate(form.faces) if _outer(form.points[list(face)].mean(0) - at, side, end)]
    form.faces, form.stuff = [form.faces[i] for i in keep], [form.stuff[i] for i in keep]
    return form


def _outer(away, side, end):
    return away[0] * side - away[2] * end > -0.006
