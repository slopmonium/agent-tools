"""Books, open in the left hand. The spine runs along -Z from the hand and the pages face +Y."""
import numpy as np

from kit.body.skin import rigid
from kit.shapes.form import RIBBON, Form, ball, curve, sweep
from kit.shapes.patch import Pattern, wrap
from kit.shapes.piece import Piece

LOW = -0.052 ## where the spine lies below the middle of the hand
NEAR, LONG = 0.030, 0.290 ## its end behind the hand, and how long the covers are


def tome(wide=0.200, lean=15.0, thick=0.030, joint="item_l", origin="grip_l"):
    """With gold corners, a clasp, lines that shine and a ribbon between the pages."""
    form, plates = Form(), Form()
    rise = np.tan(np.radians(lean))

    def cover(across, along):
        out = np.abs(across)
        return np.stack([across * wide, LOW - 0.010 + out * wide * rise + 0.012 * np.exp(-(out / 0.09) ** 2) * -1, NEAR - along * LONG], axis=-1)
    edge = lambda u, v: "trim" if abs(u) > 0.965 or v < 0.022 or v > 0.978 or abs(abs(u) - 0.075) < 0.012 else "accent"
    form.merge(wrap(Pattern(np.array([-1, -0.965, -0.6, -0.3, -0.087, -0.063, 0, 0.063, 0.087, 0.3, 0.6, 0.965, 1]), np.array([0, 0.022, 0.35, 0.65, 0.978, 1]), edge), cover, 0.007, "lining"))
    for side in (-1, 1):
        form.merge(_pages(side, wide * 0.93, rise, thick))
        for end in (0.0, 1.0):
            at = np.array([side * (wide - 0.020), LOW - 0.010 + (wide - 0.020) * rise + 0.001, NEAR - end * LONG + (0.020 if end else -0.020)])
            plates.merge(_corner(at, side, 1 if end else -1, rise))
    ribbon = curve([(0.004, LOW + thick * 0.75, NEAR - LONG + 0.03), (0.006, LOW + thick * 0.8, NEAR - 0.06), (0.010, LOW + 0.010, NEAR + 0.022), (0.014, LOW - 0.07, NEAR + 0.040), (0.006, LOW - 0.16, NEAR + 0.034)], 13)
    form.merge(sweep(ribbon, 0.0095, "accent", lambda p: (0.1, 1, 0) if p[2] < NEAR else (0, 0, 1), 0.12, RIBBON, 0.95))
    return [Piece(form, origin, rigid(joint)), Piece(plates, origin, rigid(joint), "plate")]


def _pages(side, wide, rise, thick):
    """One half of the open block: it curves up from the spine and thins toward the edge."""
    def top(out):
        return LOW + out * wide * rise + thick * (0.30 + 0.95 * np.sin(np.clip(out * 1.9, 0, np.pi * 0.62)) * (1 - 0.35 * out))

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
