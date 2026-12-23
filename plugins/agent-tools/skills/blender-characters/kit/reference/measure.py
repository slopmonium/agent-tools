"""Helps to read the proportions off a drawing. Where joints are cannot be told from a silhouette
alone, so this draws a ruler over the picture and lists the widths. Whoever looks at that names the
heights, and body.body.fitted turns them into a Body."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from kit.reference import drawing

STEPS = 20


def ruler(path, target, box=None):
    """Writes the picture with lines at every twentieth of the figure's height, 0 at the soles, and
    returns the widths of the figure at those heights and its colours."""
    rows = drawing.load(path, box)
    inside = drawing.figure(rows)
    left, top, right, bottom = drawing.bounds(inside)
    tall = bottom - top
    zoom = max(1, round(1000 / tall))
    image = Image.fromarray(rows).resize((rows.shape[1] * zoom, rows.shape[0] * zoom), Image.LANCZOS)
    paper = Image.new("RGBA", (image.width + 90, image.height), (255, 255, 255, 255))
    paper.alpha_composite(image, (90, 0))
    pen = ImageDraw.Draw(paper, "RGBA")
    widths = []
    for step in range(STEPS + 1):
        share = step / STEPS
        row = bottom - share * tall
        strong = step % 5 == 0
        pen.line([(60, row * zoom), (paper.width, row * zoom)], fill=(220, 40, 60, 200 if strong else 90), width=2 if strong else 1)
        pen.text((8, row * zoom - 8), f"{share:.2f}", (200, 30, 50), _font())
        line = min(max(int(round(row)), top), bottom - 1)
        widths.append((share, [(round((a - left) / tall, 3), round((b - left) / tall, 3)) for a, b in drawing.runs(inside, line) if b - a > 1]))
    middle = 90 + (left + right) / 2 * zoom
    pen.line([(middle, 0), (middle, paper.height)], fill=(40, 90, 220, 110))
    paper.convert("RGB").save(target)
    return {"tall": tall, "wide": round((right - left) / tall, 3), "widths": widths, "colors": drawing.colors(rows, inside)}


def said(found):
    """The result in words."""
    lines = [f"{found['tall']} pixels tall, {found['wide']} of that wide", "Height: where the figure is, from its left edge, as shares of its height"]
    lines += [f"  {height:.2f}  " + "  ".join(f"{a:.3f} to {b:.3f} ({b - a:.3f})" for a, b in stretches) for height, stretches in reversed(found["widths"])]
    return "\n".join(lines + ["Main colours: " + ", ".join(f"{code} {share:.0%}" for code, share in found["colors"])])


def _font():
    try:
        return ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        return ImageFont.load_default()
