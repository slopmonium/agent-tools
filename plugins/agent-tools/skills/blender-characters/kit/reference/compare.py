"""Lays a model over its reference picture. Both are brought to the same height, standing on the
same floor, so that only shapes differ."""
import numpy as np
from PIL import Image

from kit.reference import drawing

TALL = 900 ## pixels
ONLY_DRAWN, ONLY_MODEL = (228, 60, 78), (52, 110, 230)


def compare(drawn, model):
    """Both as RGBA rows. Gives a picture (drawing, model, both) and how well they agree: the share
    of the common area, and the differences in width by height, as shares of the figure's height."""
    drawn, model = _brought(drawn, drawing.figure(drawn)), _brought(model, model[..., 3] > 128)
    wide = max(drawn.shape[1], model.shape[1])
    drawn, model = _centred(drawn, wide), _centred(model, wide)
    a, b = drawn[..., 3] > 128, model[..., 3] > 128
    # The middles of the silhouettes need not be those of the bodies, so the best place is looked for.
    shift = max(range(-TALL // 12, TALL // 12 + 1, 3), key=lambda by: (a & np.roll(b, by, axis=1)).sum())
    model, b = np.roll(model, shift, axis=1), np.roll(b, shift, axis=1)
    both = _on_paper(drawn, 0.35)
    both[a & ~b], both[b & ~a] = ONLY_DRAWN, ONLY_MODEL
    differences = [(round(share, 2), (int(b[row].sum()) - int(a[row].sum())) / TALL) for share in np.arange(0.05, 1.0, 0.05) for row in [round((1 - share) * TALL)]]
    return np.concatenate([_on_paper(drawn), _on_paper(model), both], axis=1), (a & b).sum() / (a | b).sum(), differences


def said(agreement, differences):
    lines = [f"{agreement:.0%} of the area of both is common. Red is only in the drawing, blue only in the model.", "Height: how much wider the model is, as a share of the figure's height"]
    return "\n".join(lines + [f"  {height:.2f}  {difference:+.3f}" for height, difference in reversed(differences) if abs(difference) >= 0.01])


def _brought(rows, inside):
    left, top, right, bottom = drawing.bounds(inside)
    cut = rows[top:bottom, left:right].copy()
    cut[..., 3] = np.where(inside[top:bottom, left:right], 255, 0)
    wide = max(1, round((right - left) * TALL / (bottom - top)))
    return np.asarray(Image.fromarray(cut).resize((wide, TALL), Image.LANCZOS))


def _centred(rows, wide):
    margin = TALL // 10
    result = np.zeros((TALL, wide + 2 * margin, 4), np.uint8)
    left = (result.shape[1] - rows.shape[1]) // 2
    result[:, left:left + rows.shape[1]] = rows
    return result


def _on_paper(rows, strength=1.0):
    share = rows[..., 3:] / 255 * strength
    return np.round(rows[..., :3] * share + 255 * (1 - share)).astype(np.uint8)
