"""Robes: long skirts that are open wherever one likes, mantles over the shoulders, wide sleeves,
and what is worn under them. Edges and hems are functions, so nothing has to be the same on both sides."""
import numpy as np

from kit.body.skin import FORE, PAULDRON, SLEEVE, SPINE, TORSO, hanging, smooth
from kit.body.standard import HIP_HEIGHT, WAIST, Sheet
from kit.parts.cloth import pleats
from kit.shapes.form import Form, Profile, around, ball, bump, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece, pair


def _constant(value):
    return value if callable(value) else lambda at: np.full(np.shape(at), float(value))


def falling_to(places):
    """A hem through (degrees, height), in one smooth line around the body."""
    degrees, heights = np.array(sorted(places), float).T
    around_ = Profile([(at + turn, height) for turn in (-360, 0, 360) for at, height in zip(degrees, heights)])
    return lambda at: around_(np.asarray(at, float) % 360)[0]


def gown_sheet(bulk, length=1.0, title="skirt"):
    """Joints that swing a long skirt. [length] 1 ends at the calves. They are close enough together
    for a game to drape it over the legs."""
    b = bulk
    rows = [(0.02, 0.130 * b, 0.108 * b, 0.0), (-0.15, 0.162 * b, 0.144 * b, 0.0), (-0.33, 0.195 * b, 0.186 * b, 0.008), (-0.525, 0.230 * b, 0.230 * b, 0.022), (-0.72, 0.262 * b, 0.268 * b, 0.040)]
    return Sheet(title, "hips", [18.0 + 36.0 * column for column in range(10)], [(HIP_HEIGHT + 0.02 + (height - 0.02) * length, *rest) for height, *rest in rows], True)


def gown(bulk, sheet, hem, start=0.0, end=360.0, stuff="cloth", inside="lining", border="trim", band=None, folds=11, out=0.0, flare=1.0, thick=0.006, seed=0.0, emblem=None, emblem_at=(0.5, 0.62), emblem_size=(0.07, 0.16), emblem_stuff="trim", columns=57):
    """A skirt from the waist down. [hem] gives a height below the hips for degrees around, [start]
    and [end] the degrees of its two edges for a share of the way down, 0 to 1. They may pass each
    other in front, like a robe that is wrapped around. [band] is a second, broader border of
    another stuff above the first. An [emblem] lies where the share across and along say. More
    [columns] make a jagged hem sharper."""
    b = bulk
    rows = Profile([(0.09, 0.106 * b + 0.010, 0.086 * b + 0.010), (0.0, 0.133 * b, 0.111 * b), (-0.14, 0.160 * b, 0.144 * b), (-0.34, 0.196 * b, 0.188 * b, 0.010),
                    (-0.56, 0.232 * b, 0.235 * b, 0.025), (-0.80, 0.272 * b, 0.282 * b, 0.050)])
    top, hem, start, end = 0.09, _constant(hem), _constant(start), _constant(end)
    closed = float(end(1.0) - start(1.0)) > 359.0

    def surface(across, along):
        along = np.maximum(along, 0.0)
        low, high = start(along), end(along)
        degrees = low + (high - low) * across
        height = top + (hem(degrees % 360) - top) * along
        width, depth, back = rows(height)
        reach = np.clip((top - height) / 0.75, 0, 1)
        wide = 1 + (flare - 1) * reach
        fold = 1 + pleats(degrees, folds, seed) * 0.085 * reach**0.8 * (1.0 if closed else np.clip(np.minimum(across, 1 - across) * 14, 0.25, 1))
        # Where the edges pass each other, one lies over the other.
        over = 0.008 * np.clip(across, 0, 1) if np.any(high - low > 361.0) else 0.0
        return around(degrees, width * fold * wide + out + over, depth * fold * wide + out + over, height, back * wide)

    def bordered(across, along):
        edge = min(across, 1 - across)
        if along > 0.972 or edge < 0.012 and not closed:
            return border
        return band if band and 0.905 < along < 0.955 else stuff
    vs = lines(0, 1, 15, 0.905, 0.955, 0.972) if band else lines(0, 1, 15, 0.972)
    pattern = Pattern(lines(0, 1, columns, 0.012, 0.988), vs, bordered)
    for polygon in emblem or []:
        pattern.mark([(emblem_at[0] + x * emblem_size[0], emblem_at[1] - y * emblem_size[1]) for x, y in polygon], emblem_stuff)
    return [Piece(wrap(pattern, surface, thick, inside), "hips", hanging(sheet))]


def mantle_sheet(bulk, title="mantle", reach=0.34):
    """Joints that swing a mantle, all around the shoulders."""
    b = bulk / 0.92
    rows = [(0.36, 0.205 * b, 0.120 * b, 0.004), (0.36 - reach * 0.45, 0.240 * b, 0.152 * b, 0.010), (0.36 - reach, 0.262 * b, 0.190 * b, 0.022)]
    return Sheet(title, "torso", [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0], [(WAIST + height, *rest) for height, *rest in rows], True)


## A mantle's fall over the neck and the shoulders, for a bulk of 0.92: height above the waist, half-width, half-depth and how far back.
_FALL = [(0.482, 0.068, 0.068, 0.002), (0.474, 0.112, 0.084, 0.002), (0.462, 0.160, 0.100, 0.002), (0.438, 0.197, 0.114, 0.003), (0.395, 0.219, 0.127, 0.004), (0.33, 0.234, 0.141, 0.006),
         (0.24, 0.247, 0.160, 0.010), (0.12, 0.258, 0.184, 0.020), (0.0, 0.266, 0.205, 0.032), (-0.15, 0.276, 0.228, 0.045), (-0.40, 0.290, 0.258, 0.060)]


def mantle(bulk, sheet, hem, start=8.0, end=352.0, stuff="accent", inside="lining", border="trim", emblem=None, emblem_at=(180, 0.62), out=0.0, folds=13):
    """Lies on the shoulders, goes along with the arms and hangs from there. [hem] gives a height
    above the waist for degrees around, [start] and [end] the edges for a share of the way down."""
    b = bulk / 0.92
    table = np.array(_FALL)
    path = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(table[:, :2], axis=0), axis=1))])
    fall = Profile([(at, *row) for at, row in zip(path, table)])
    reach = lambda height: np.interp(height, table[::-1, 0], path[::-1])
    hem, start, end = _constant(hem), _constant(start), _constant(end)

    def surface(across, along):
        along = np.maximum(along, 0.0)
        low, high = start(along), end(along)
        degrees = low + (high - low) * across
        height, width, depth, back = fall(reach(hem(degrees % 360)) * along)
        hang = np.clip((0.44 - height) / 0.45, 0, 1)
        fold = 1 + pleats(degrees, folds, 0.4) * (0.006 + 0.10 * hang)
        return around(degrees, width * b * fold + out, depth * b * fold + out, height, back)

    def bordered(across, along):
        return border if along > 0.955 or min(across, 1 - across) < 0.014 else stuff
    pattern = Pattern(lines(0, 1, 49, 0.014, 0.986), lines(0, 1, 13, 0.955), bordered)
    for polygon in emblem or []:
        middle = (emblem_at[0] - start(0.5)) / (end(0.5) - start(0.5))
        pattern.mark([(middle + x * 0.070, emblem_at[1] - y * 0.20) for x, y in polygon], border)
    return [Piece(wrap(pattern, surface, 0.006, inside), "torso", _on_shoulders(sheet))]


def _on_shoulders(sheet):
    """Over the arms a mantle goes with them, and the more so further down."""
    hang = hanging(sheet)
    top = WAIST + 0.45

    def weigh(points):
        result = hang(points)
        angle = np.degrees(np.arctan2(points[:, 0], -points[:, 2]))
        aside = smooth(24, 82, np.abs(angle)) * (1 - smooth(122, 156, np.abs(angle)))
        out = smooth(0.085, 0.165, np.abs(points[:, 0]))
        share = aside * out * np.interp(points[:, 1], [top - 0.32, top - 0.16, top], [0.74, 0.86, 0.88])
        lower = smooth(top - 0.05, top - 0.20, points[:, 1])
        result = {joint: weight * (1 - share) for joint, weight in result.items()}
        for side, here in (("r", angle > 0), ("l", angle <= 0)):
            result[f"pauldron_{side}"] = share * here * (1 - lower)
            result[f"arm_{side}"] = share * here * lower
        return result
    return weigh


def wide_sleeves(bulk, stuff="cloth", inside="lining", border="trim", top=-0.015, length=0.255, drop=0.11, wide=0.118):
    """From below the elbow, wide at the wrist and longest underneath when the forearm is raised.
    Wear them over armour.sleeves."""
    b = bulk
    rows = Profile([(0.0, 0.050 * b, 0.053 * b, 0.0), (0.30, 0.056 * b, 0.062 * b, 0.003), (0.65, 0.074 * b, 0.088 * b, 0.012), (1.0, 0.098 * b, wide * b, 0.026)])

    def surface(degrees, along):
        along = np.maximum(along, 0.0)
        # The back of a hanging arm is the underside of a raised one.
        under = np.clip(-np.cos(np.radians(degrees)), 0, 1)
        width, depth, back = rows(along)
        fold = 1 + 0.07 * along**1.5 * np.sin(np.radians(degrees) * 7 + 0.8)
        return around(degrees, width * fold, depth * fold, top - (length + drop * under**1.5) * along, back)
    form = wrap(Pattern(np.linspace(-180, 180, 29), lines(0, 1, 9, 0.945), lambda _u, v: border if v > 0.945 else stuff), surface, 0.005, inside)
    return pair(Piece(form, "fore_r", FORE))


def arms(bulk, stuff="skin"):
    """Bare arms, or a tight sleeve. [stuff] may be a function of degrees and height below the shoulder."""
    b = bulk
    rows = Profile([(0.050, 0.010, 0.012), (0.040, 0.030 * b, 0.034 * b), (0.0, 0.046 * b, 0.050 * b), (-0.09, 0.045 * b, 0.049 * b), (-0.20, 0.039 * b, 0.043 * b),
                    (-0.28, 0.036 * b, 0.039 * b), (-0.34, 0.038 * b, 0.042 * b), (-0.44, 0.030 * b, 0.033 * b), (-0.50, 0.024 * b, 0.028 * b)])

    def surface(degrees, height):
        width, depth = rows(height)
        return around(degrees, width, depth, height)
    return pair(Piece(wrap(Pattern(np.linspace(-180, 180, 15), np.linspace(-0.50, 0.050, 21), stuff), surface), "arm_r", SLEEVE))


def bodice(outline, stuff="cloth", out=0.010, low=-0.07, top=0.44, back=None):
    """Follows the trunk closely. [stuff] may be a function of degrees and height above the waist,
    and [top] of degrees."""
    top = _constant(top)

    def surface(degrees, along):
        height = low + (top(degrees) - low) * along
        width, depth, behind = outline(np.maximum(height, -0.04))
        turned = np.abs(degrees)
        chest = 0.016 * bump(turned, 30, 25) * bump(height, 0.330, 0.055) - 0.004 * bump(turned, 0, 9) * bump(height, 0.330, 0.05)
        chest = chest - 0.009 * bump(height, 0.085, 0.055) # tight under a sash or belt
        return around(degrees, width + out + np.where(chest > 0, chest * 0.5, chest), depth + out + chest, height, behind)
    made = stuff if not callable(stuff) else lambda degrees, along: stuff(degrees, low + (float(top(degrees)) - low) * along)
    return surface, Pattern(lines(-180, 180, 41, -9, 9, -7, 7), np.linspace(0, 1, 18), made)


def worn(surface, pattern, thick=0.0, inside="under", lift=None):
    """A bodice as a piece."""
    return [Piece(wrap(pattern, surface, thick, inside, lift, back=thick > 0), "torso", SPINE)]


def collar(stuff="pale", border="trim", high=0.532):
    """A tight collar that stands around the neck."""
    rows = Profile([(0.440, 0.092, 0.078, 0.002), (0.462, 0.066, 0.064, 0.002), (0.490, 0.050, 0.052, 0.002), (0.532, 0.046, 0.051, 0.000)])

    def surface(degrees, height):
        width, depth, back = rows(height)
        return around(degrees, width, depth, height + 0.010 * np.cos(np.radians(degrees - 180)) * smooth(0.45, 0.53, height), back)
    return [Piece(wrap(Pattern(np.linspace(-180, 180, 25), np.array([0.440, 0.450, 0.462, 0.478, 0.495, 0.510, high - 0.008, high]), lambda _u, v: border if v > high - 0.008 else stuff), surface, 0.004, stuff), "torso", TORSO)]


def brooch(at, size=0.022, tails=0.0):
    """A jewel in gold with rays, and on request two short ribbons below it."""
    form = Form()
    at = np.asarray(at, float)
    form.merge(ball(size, "trim", at, (1, 1.15, 0.42), 10, 5), ball(size * 0.68, "glow", at + (0, 0, -size * 0.28), (1, 1.2, 0.62), 10, 5, 0.92))
    for turn in range(8):
        angle = turn * np.pi / 4
        way = np.array([np.sin(angle), np.cos(angle) * 1.12, 0])
        long = 1.75 if turn % 2 == 0 else 1.4
        form.merge(sweep([at + way * size * 0.8, at + way * size * 1.15, at + way * size * long], [size * 0.16, size * 0.20, size * 0.02], "trim", (0, 0, -1), 0.6, [(1, 0), (0, 1), (-1, 0), (0, -1)]))
    for side in (-1, 1) if tails else ():
        path = curve([at + (0.004 * side, -size, 0.004), at + (0.014 * side, -size - tails * 0.5, -0.004), at + (0.020 * side, -size - tails, -0.002)], 7)
        form.merge(sweep(path, [size * 0.3, size * 0.42, size * 0.46, size * 0.5, size * 0.54, size * 0.58, size * 0.6], "accent", (0, 0, -1), 0.12))
    return [Piece(form, "torso", TORSO)]
