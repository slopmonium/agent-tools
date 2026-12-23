"""Puts pictures together with Pillow: sheets to look at and films. Pictures are arrays of RGBA
rows, 0 to 255."""
import os

import numpy as np

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as missing:
    raise ImportError("Pictures need Pillow in Blender's own Python: install python3-pil if Blender is a system package, or run its python with -m pip install pillow") from missing

PAPER, INK, FAINT = (216, 219, 230), (40, 44, 70), (110, 114, 140)
COLORS = 128


def sheet(rows, path, titles=()):
    """[rows] are lists of pictures, and [titles] what stands left above each row."""
    height, width = rows[0][0].shape[:2]
    result = Image.new("RGB", (width * max(len(row) for row in rows), height * len(rows)), PAPER)
    for index, row in enumerate(rows):
        for column, picture in enumerate(row):
            _paste(result, picture, (column * width, index * height))
    for index, title in enumerate(titles):
        _write(result, title, (10, index * height + 8), 16)
    return _saved(result, path)


def film(frames, path, seconds, titles=()):
    """A GIF. Viewers show nothing faster than 50 pictures a second. One palette for all pictures
    keeps the background still."""
    images = []
    for index, picture in enumerate(frames):
        image = Image.new("RGB", (picture.shape[1], picture.shape[0]), PAPER)
        _paste(image, picture, (0, 0))
        if titles:
            _write(image, titles[index], (12, 10), 18)
        images.append(image)
    some = [images[i] for i in np.linspace(0, len(images) - 1, min(len(images), 6)).astype(int)]
    strip = Image.new("RGB", (some[0].width, some[0].height * len(some)))
    for index, image in enumerate(some):
        strip.paste(image, (0, some[0].height * index))
    palette = strip.quantize(COLORS, method=Image.Quantize.MEDIANCUT)
    flat = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in images]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    flat[0].save(path, save_all=True, append_images=flat[1:], duration=max(round(seconds * 1000), 20), loop=0, disposal=1)
    return path


def beside(pictures):
    return np.concatenate(pictures, axis=1)


def _paste(onto, picture, at):
    image = Image.fromarray(picture, "RGBA")
    onto.paste(image, at, image)


def _write(image, text, at, size):
    head, _, rest = text.partition("|")
    pen = ImageDraw.Draw(image)
    pen.text(at, head.strip(), INK, _font(size))
    if rest:
        pen.text((at[0], at[1] + size * 1.35), rest.strip(), FAINT, _font(size * 0.75))


def _font(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", round(size))
    except OSError:
        return ImageFont.load_default()


def _saved(image, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    image.save(path)
    return path
