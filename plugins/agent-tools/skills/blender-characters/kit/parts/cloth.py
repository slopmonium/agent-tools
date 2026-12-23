"""Cloth and plates that hang from the belt and the shoulders and swing, and what is worn below."""
import numpy as np

from kit.shapes.form import Form, Profile, around, ball, bump, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.body.standard import CHIN, HEAD_SIZE, HIP_HEIGHT, WAIST, Sheet
from kit.shapes.piece import Piece
from kit.body.skin import SPINE, TORSO, hanging


def cape_sheet(bulk, length=1.0):
    """Joints that swing a cape. [length] 1 ends above the ankles, 0.5 at the hips."""
    b = bulk
    rows = [(0.36, 0.170 * b, 0.120 * b, 0.014), (0.12, 0.196 * b, 0.146 * b, 0.022), (-0.12, 0.222 * b, 0.190 * b, 0.034), (-0.36, 0.250 * b, 0.222 * b, 0.048), (-0.60, 0.270 * b, 0.240 * b, 0.060)]
    return Sheet("cape", "torso", [112.0, 146.0, 180.0, 214.0, 248.0], _raised(_shortened(rows, length), WAIST))


def skirt_sheet(bulk, length=1.0):
    """Joints that swing a skirt, coat tails or a long tunic. [length] 1 ends below the knees."""
    b = bulk
    rows = [(0.03, 0.130 * b, 0.108 * b, 0.0), (-0.20, 0.180 * b, 0.160 * b, 0.0), (-0.44, 0.215 * b, 0.200 * b, 0.0), (-0.66, 0.240 * b, 0.230 * b, 0.0)]
    return Sheet("skirt", "hips", [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0], _raised(_shortened(rows, length), HIP_HEIGHT), True)


def ribbon_sheet(places=((0.146, 0.042, 0.110), (0.046, 0.067, 0.135), (-0.054, 0.067, 0.135), (-0.137, 0.067, 0.127)), columns=(160.0, 200.0), title="hair"):
    """Joints that swing ribbons or long hair behind the head. Places are height above the chin,
    half the distance between the outer columns, and how far behind the middle of the head."""
    return Sheet(title, "head", list(columns), _raised([(CHIN[1] + up * HEAD_SIZE, width * HEAD_SIZE, 0.025 * HEAD_SIZE, CHIN[2] + back * HEAD_SIZE) for up, width, back in places], HIP_HEIGHT + 0.52))


def _raised(rows, by):
    return [(height + by, width, depth, back) for height, width, depth, back in rows]


def _shortened(rows, length):
    """The upper part of an outline, with as many rows."""
    if length == 1.0:
        return rows
    heights = np.array([row[0] for row in rows])
    wanted = heights[0] + (heights - heights[0]) * length
    return [(height, *(np.interp(height, heights[::-1], np.array([row[i] for row in rows])[::-1]) for i in (1, 2, 3))) for height in wanted]


def pleats(degrees, count, seed=0.0):
    """Folds with round backs and narrow valleys, no two alike."""
    phase = np.radians(degrees) * count + seed + 0.55 * np.sin(np.radians(degrees) * 3 + seed)
    return (1 - 2 * np.abs(np.sin(phase / 2)) ** 1.4) * -1


def _mark(pattern, emblem, middle, size):
    """An emblem is a list of polygons between -1 and 1, y up. [size] is half its width and height
    in the pattern's own measures."""
    for polygon in emblem or []:
        pattern.mark([(middle[0] + x * size[0], middle[1] + y * size[1]) for x, y in polygon], "trim")
    return pattern


def cape(bulk, sheet, emblem=None, length=1.0, stuff="accent", band="cloth", inside="lining", collar="accent"):
    """With a border, a [band] of another stuff above it, a rolled collar and a clasp on each side."""
    b = bulk
    rows = Profile([(0.455, 0.090 * b, 0.074 * b, 0.010), (0.42, 0.150 * b, 0.104 * b, 0.012), (0.32, 0.178 * b, 0.130 * b, 0.014), (0.12, 0.196 * b, 0.148 * b, 0.022),
                    (-0.12, 0.222 * b, 0.190 * b, 0.034), (-0.36, 0.250 * b, 0.222 * b, 0.048), (-0.62, 0.272 * b, 0.242 * b, 0.060)])
    top, hem = 0.455, 0.36 - 0.96 * length

    def surface(degrees, height):
        width, depth, back = rows(height)
        hang = np.clip((top - height) / (top - hem), 0, 1)
        fold = 1 + pleats(degrees, 9, 0.6) * (0.016 + 0.105 * hang**1.1)
        # Longest in the middle.
        lower = height - 0.045 * hang**3 * np.cos(np.radians(degrees - 180)) ** 2 + 0.03 * hang**3
        return around(degrees, width * fold, depth * fold, lower, back)

    def made(degrees, height):
        side = min(degrees - 98, 262 - degrees)
        if height < hem + 0.030 or side < 4:
            return "trim"
        return band if hem + 0.040 < height < hem + 0.085 else stuff
    us = lines(98, 262, 34, 102, 258)
    vs = lines(hem, top, 13, hem + 0.030, hem + 0.040, hem + 0.085)
    pattern = _mark(Pattern(us, vs, made), emblem, (180, -0.035), (25, 0.105))
    form = wrap(pattern, surface, 0.007, inside)
    # A rolled collar from one clasp around the neck to the other.
    roll = Form()
    path = curve([(0.112 * b, 0.418, -0.050), (0.140 * b, 0.436, 0.000), (0.108 * b, 0.468, 0.062), (0.0, 0.486, 0.090), (-0.108 * b, 0.468, 0.062), (-0.140 * b, 0.436, 0.000), (-0.112 * b, 0.418, -0.050)], 19)
    widths = np.interp(np.linspace(0, 1, 19), [0, 0.12, 0.5, 0.88, 1], [0.012, 0.019, 0.025, 0.019, 0.012]) * (1 + 0.10 * np.sin(np.arange(19) * 2.1))
    roll.merge(sweep(path, widths, collar, lambda p: (p[0], 0.05, p[2]), 0.85, shade=0.94))
    clasps = Form()
    for side in (-1, 1):
        at = np.array([0.112 * b * side, 0.416, -0.056])
        clasps.merge(ball(0.021, "trim", at, (1, 1, 0.5), 10, 4), ball(0.012, "glow", at + (0, 0, -0.007), (1, 1, 0.6), 8, 4, 0.85))
    return [Piece(form, "torso", hanging(sheet)), Piece(roll, "torso", TORSO), Piece(clasps, "torso", TORSO)]


def skirt(bulk, sheet, length=1.0, opening=58, stuff="cloth", inside="lining"):
    """Pleated, and open in front by so many degrees to each side."""
    b = bulk
    low = 0.03 - 0.585 * length
    rows = Profile([(0.09, 0.106 * b + 0.010, 0.086 * b + 0.010), (0.0, 0.132 * b, 0.110 * b), (-0.14, 0.162 * b, 0.146 * b), (-0.34, 0.200 * b, 0.190 * b, 0.01), (-0.56, 0.225 * b, 0.225 * b, 0.02)])

    def surface(degrees, height):
        width, depth, back = rows(height)
        fold = 1 + pleats(degrees, 13) * 0.115 * np.clip((0.09 - height) / 0.65, 0, 1)
        return around(degrees, width * fold, depth * fold, height, back)

    def bordered(_u, v):
        return "trim" if low + 0.012 < v < low + 0.030 else stuff
    pattern = Pattern(np.linspace(opening, 360 - opening, 45), lines(low, 0.09, 9, low + 0.012, low + 0.030), bordered)
    return [Piece(wrap(pattern, surface, 0.006, inside), "hips", hanging(sheet))]


def tassets(bulk, sheet):
    """Three plates over each hip."""
    b = bulk
    form = Form()
    rows = Profile([(0.06, 0.124 * b + 0.014, 0.100 * b + 0.018), (-0.02, 0.150 * b + 0.010, 0.128 * b + 0.010), (-0.14, 0.178 * b, 0.158 * b), (-0.24, 0.200 * b, 0.180 * b)])
    for low, high, half, out in ((-0.178, -0.085, 30, 0.0), (-0.105, -0.015, 34, 0.007), (-0.035, 0.055, 37, 0.014)):
        def surface(across, along):
            height = high + (low - high) * along - 0.026 * np.cos(across * np.pi / 2) * along
            width, depth = rows(height)
            swell = out + 0.006 * bump(across, 0, 0.14)
            return around(90 + across * half * (1 + 0.10 * along), width + swell, depth + swell, height)
        form.merge(wrap(Pattern(lines(-1, 1, 9, -0.90, 0.90), np.array([0, 0.45, 0.83, 0.86, 1.0]), lambda u, v: "trim" if v > 0.85 or abs(u) > 0.90 else "metal"),
                        surface, 0.005, lift=lambda _u, v: np.where(v > 0.85, 0.0022, 0.0), back=False))
    return [Piece(form, "hips", hanging(sheet), "plate"), Piece(form.mirrored(), "hips", hanging(sheet), "plate")]


def tabard(bulk, sheet, emblem=None):
    """A long panel in front with a pointed end."""
    b = bulk
    rows = Profile([(0.075, 0.12 * b, 0.092 * b + 0.024), (-0.06, 0.15 * b, 0.130 * b), (-0.24, 0.17 * b, 0.152 * b), (-0.50, 0.185 * b, 0.170 * b)])

    def surface(across, along):
        height = 0.075 - along * (0.455 + 0.075 * (1 - np.abs(across)))
        width, depth = rows(height)
        wave = 0.006 * np.sin(across * 5.0 + 0.6) * along
        return around(across * (21 + 3 * along), width + wave, depth + wave, height)

    def stuff(across, along):
        return "trim" if abs(across) > 0.86 or along > 0.955 else "accent"
    pattern = Pattern(lines(-1, 1, 9, -0.86, 0.86), lines(0, 1, 10, 0.955), stuff)
    _mark(pattern, emblem, (0, 0.60), (0.56, -0.090))
    return [Piece(wrap(pattern, surface, 0.006, "lining"), "hips", hanging(sheet))]


def belt(bulk):
    b = bulk
    form, metal = Form(), Form()
    rows = Profile([(0.052, 0.116 * b + 0.018, 0.094 * b + 0.020), (0.085, 0.112 * b + 0.019, 0.090 * b + 0.021), (0.118, 0.106 * b + 0.018, 0.086 * b + 0.020)])

    def surface(degrees, height):
        return around(degrees, *rows(height)[:2], height)
    form.merge(wrap(Pattern(np.linspace(-180, 180, 25), np.array([0.054, 0.062, 0.108, 0.116]), lambda _u, v: "trim" if v < 0.062 or v > 0.108 else "leather"), surface, 0.004, back=False))
    front = np.array([0, 0.085, -0.090 * b - 0.024])
    metal.merge(ball(0.040, "trim", front, (1.0, 1.0, 0.32), 6, 4), ball(0.025, "glow", front + (0, 0, -0.008), (1.0, 1.0, 0.40), 6, 4, 0.8))
    for degrees in (-62, -38, 38, 62, 118, 150, 180, 210, 242):
        metal.merge(ball(0.0085, "trim", surface(np.array([degrees]), np.array([0.085]))[0], (1, 1, 1), 6, 4))
    return [Piece(form, "hips", SPINE), Piece(metal, "hips", SPINE)]


def shirt(outline):
    """Cloth that shows under armour, from the hips to the chest. In the torso's own heights."""
    def surface(degrees, height):
        width, depth, back = outline(height)
        folds = 0.0025 * np.sin(np.radians(degrees) * 9) * bump(height, 0.10, 0.06)
        return around(degrees, width + 0.008 + folds, depth + 0.008 + folds, height, back)
    return [Piece(wrap(Pattern(np.linspace(-180, 180, 21), np.linspace(-0.04, 0.24, 6), "cloth"), surface), "torso", SPINE)]


def jacket(outline, stuff="cloth", border="trim", open_to=0.30, collar=True):
    """A fitted jacket from the hips to the neck, closed in front up to a height above the waist,
    where a shirt shows. Wear it with armour.sleeves."""
    top, hem = 0.455, -0.075

    def body(degrees, height):
        width, depth, back = outline(np.maximum(height, -0.04))
        flare = 0.012 * np.clip((0.02 - height) / 0.095, 0, 1) - 0.007 * bump(height, 0.035, 0.05) # tight under a belt
        folds = 0.0028 * np.sin(np.radians(degrees) * 7 + height * 30) * bump(height, 0.12, 0.07)
        return around(degrees, width + 0.012 + flare + folds, depth + 0.012 + flare + folds, height, back)

    def bordered(degrees, height):
        return border if hem + 0.012 < height < hem + 0.024 or height <= open_to and 1.0 < abs(degrees) < 5.0 else stuff
    pattern = Pattern(lines(-180, 180, 37, -5, -1, 1, 5), lines(hem, top, 16, hem + 0.012, hem + 0.024, open_to), bordered)
    for reach, made_of in ((0, "under"), (5, border)): # the opening, then the edge around it
        pattern.mark([(-32 - reach, top + 0.001), (-6 - reach, open_to), (6 + reach, open_to), (32 + reach, top + 0.001)], made_of)
    form = wrap(pattern, body)
    result = [Piece(form, "torso", SPINE)]
    if collar:
        rows = Profile([(0.440, 0.098, 0.086, 0.004), (0.470, 0.070, 0.068, 0.004), (0.505, 0.062, 0.064, 0.008), (0.530, 0.070, 0.073, 0.012)])

        def stand(degrees, height):
            width, depth, back = rows(height)
            return around(degrees, width, depth, height + 0.012 * np.cos(np.radians(degrees - 180)) * (height - 0.44) / 0.09, back)
        result.append(Piece(wrap(Pattern(np.linspace(22, 338, 25), np.array([0.440, 0.470, 0.500, 0.520, 0.530]), lambda _u, v: border if v > 0.519 else stuff), stand, 0.005, "under"), "torso", TORSO))
    return result


def sash(bulk, stuff="accent", out=0.0):
    """Cloth wound around the waist, for those who wear no belt. [out] is room for what is below it."""
    b = bulk
    rows = Profile([(0.035, 0.118 * b + 0.012, 0.096 * b + 0.012), (0.085, 0.112 * b + 0.017, 0.090 * b + 0.017), (0.135, 0.102 * b + 0.014, 0.084 * b + 0.014)])

    def surface(degrees, height):
        width, depth = rows(height)[:2]
        width, depth = width + out, depth + out
        fold = 0.004 * np.sin(height * 190 + np.sin(np.radians(degrees)) * 1.6)
        return around(degrees, width + fold, depth + fold, height + 0.010 * np.sin(np.radians(degrees)))
    return [Piece(wrap(Pattern(np.linspace(-180, 180, 25), np.linspace(0.035, 0.135, 9), stuff), surface, 0.004, back=False), "hips", SPINE)]


def scarf(stuff="accent"):
    """Wound twice around the neck."""
    form = Form()
    for turn, (height, wide, thick) in enumerate(((0.452, 0.088, 0.026), (0.488, 0.076, 0.022))):
        angle = np.linspace(0, 2 * np.pi, 21)[:-1] + turn
        path = np.stack([np.sin(angle) * wide, height + 0.010 * np.cos(angle * 2 + turn) - 0.008 * np.cos(angle), 0.004 - np.cos(angle) * wide * 0.94], axis=-1)
        form.merge(sweep(path, thick * (1 + 0.10 * np.sin(angle * 5)), stuff, (0, 1, 0), 0.85, shade=1.0 - 0.07 * turn, loop=True))
    return [Piece(form, "torso", TORSO)]
