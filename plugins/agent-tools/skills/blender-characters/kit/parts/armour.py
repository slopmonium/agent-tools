"""Plate armour from the neck to the wrists."""
import numpy as np

from kit.shapes.form import Form, Profile, around, ball, bump, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece, pair
from kit.body.skin import FORE, ROLL, PAULDRON, SLEEVE, SPINE, TORSO

BAND = 0.010


def banded(low, high, count, both=True):
    """Cutting lines with a border at the far end, or at both, and a step up to it."""
    way = 1 if high > low else -1
    extra = [high - way * BAND, high - way * (BAND + 0.0025)]
    if both:
        extra += [low + way * BAND, low + way * (BAND + 0.0025)]
    return lines(low, high, count, *extra)


def _border(low, high, both=True, stuff="metal"):
    """Gold where the border is."""
    top, bottom = max(low, high), min(low, high)

    def pick(_u, v):
        near_far = abs(v - high) < BAND
        near_start = both and abs(v - low) < BAND
        return "trim" if near_far or near_start else stuff
    return pick


def _raised(low, high, both=True, by=0.003):
    def lift(_u, v):
        edge = np.abs(v - high) < BAND + 0.001
        if both:
            edge = edge | (np.abs(v - low) < BAND + 0.001)
        return np.where(edge, by, 0.0)
    return lift


def breastplate(outline):
    """Follows the torso. [outline] is the trunk's, as measures.trunk gives it."""
    def surface(degrees, height, out=0.0):
        width, depth, back = outline(height)
        turned = np.abs(degrees)
        keel = 0.012 * bump(degrees, 0, 11) * np.interp(height, [0.16, 0.24, 0.36, 0.45], [0.3, 1.0, 0.9, 0.0])
        chest = 0.014 * bump(turned, 30, 26) * bump(height, 0.335, 0.062)
        waist = 0.014 * np.exp(-np.clip(height - 0.150, 0, 1) / 0.014)
        blades = 0.008 * bump(turned, 145, 24) * bump(height, 0.34, 0.07)
        ease = np.interp(height, [0.15, 0.25, 0.42, 0.46], [0.015, 0.016, 0.012, 0.006]) + out
        return around(degrees, width + ease + waist + (chest + blades) * 0.6, depth + ease + waist + keel + chest + blades, height, back)

    around_body = np.linspace(-180, 180, 29)
    form = wrap(Pattern(around_body, banded(0.150, 0.462, 10), _border(0.150, 0.462)), surface, lift=_raised(0.150, 0.462))

    # A second plate over the belly rises to a point.
    def top(degrees):
        return 0.195 + 0.090 * np.clip(1 - np.abs(degrees) / 84, 0, 1) ** 1.6

    def belly(degrees, along):
        return surface(degrees, 0.158 + (top(degrees) - 0.158) * along, 0.006)
    form.merge(wrap(Pattern(np.linspace(-84, 84, 19), np.array([0, 0.3, 0.6, 0.84, 0.87, 1.0]), lambda _u, v: "trim" if v > 0.86 else "metal"),
                    belly, 0.007, lift=lambda _u, v: np.where(v > 0.86, 0.0025, 0.0), back=False))
    return [Piece(form, "torso", SPINE, "plate"), Piece(_filigree(surface), "torso", TORSO)]


def _filigree(surface):
    """Gold vines from a jewel to the shoulders."""
    form = Form()
    def on(degrees, height, out=0.002):
        return surface(np.array([degrees]), np.array([height]), out)[0]
    for side in (-1, 1):
        for places, width in (
            ([(2, 0.322), (14, 0.330), (30, 0.362), (46, 0.412), (54, 0.440)], 0.0062),
            ([(24, 0.350), (30, 0.390), (22, 0.415), (17, 0.400), (20, 0.390)], 0.0042),
            ([(2, 0.300), (12, 0.292), (26, 0.302), (34, 0.322), (28, 0.332)], 0.0042),
        ):
            path = curve([on(degrees * side, height) for degrees, height in places], 9)
            taper = width * np.array([0.7, 1, 1, 0.95, 0.9, 0.8, 0.7, 0.55, 0.25])
            form.merge(sweep(path, taper, "trim", lambda p: (p[0], 0, p[2]), 0.7, [(1, 0), (0, 1), (-1, 0), (0, -1)]))
    jewel = on(0, 0.312, 0.004)
    form.merge(ball(0.0215, "trim", jewel, (0.86, 1.25, 0.42), 8, 4), ball(0.0160, "glow", jewel + (0, 0, -0.005), (0.84, 1.30, 0.62), 8, 6, 0.9))
    return form


def gorget():
    """The collar, of two rings."""
    form = Form()
    for rows, low, high in (
        ([(0.435, 0.108, 0.088, 0.002), (0.455, 0.090, 0.078, 0.002), (0.478, 0.074, 0.071, 0.002)], 0.435, 0.478),
        ([(0.470, 0.069, 0.066, 0.002), (0.495, 0.061, 0.060, 0.001), (0.520, 0.066, 0.066, 0.004)], 0.470, 0.520),
    ):
        profile = Profile(rows)

        def surface(degrees, height):
            width, depth, back = profile(height)
            return around(degrees, width, depth + 0.006 * bump(degrees, 0, 14), height - 0.006 * bump(degrees, 0, 40) * (height - low) / (high - low), back)
        form.merge(wrap(Pattern(np.linspace(-180, 180, 21), banded(low, high, 3, False), _border(low, high, False)), surface, 0.005, lift=_raised(low, high, False, 0.002), back=low > 0.46))
    return [Piece(form, "torso", TORSO, "plate")]


def pauldrons(size=0.88, crest=False):
    """Three plates over each shoulder, every one coming out from under the one above. The [crest]
    is a small crown on the top one."""
    form = Form()

    def shell(low, high, radius, flare, point):
        def surface(degrees, along):
            # From the top of a dome down to a lower edge that dips at the outside.
            height = low + (high - low) * along
            round_ = np.sqrt(np.clip(1 - np.clip(height / 0.094, 0, 1) ** 2, 0, 1))
            edge = np.clip(np.cos(np.radians(degrees * 0.72)), 0, 1)
            reach = radius * round_ + flare * along**2 + 0.007 * bump(degrees, 0, 13) * np.clip(along * 2, 0, 1)
            angle = np.radians(degrees)
            return np.stack([0.010 + np.cos(angle) * reach, height - point * edge**2 * along, np.sin(angle) * reach * 1.06], axis=-1)
        return surface
    for low, high, radius, flare, point, count in ((-0.022, -0.074, 0.083, 0.008, 0.034, 4), (0.014, -0.040, 0.088, 0.008, 0.032, 4), (0.0939, 0.002, 0.092, 0.007, 0.030, 7)):
        vs = np.concatenate([np.linspace(0, 0.84, count), [0.87, 1.0]])
        form.merge(wrap(Pattern(np.linspace(-146, 146, 19), vs, lambda _u, v: "trim" if v > 0.86 else "metal"),
                        shell(low, high, radius, flare, point), 0.005, "under", lambda _u, v: np.where(v > 0.86, 0.0025, 0.0), back=low < 0))
    plates = Piece(form.moved(scale=size), "arm_r", PAULDRON, "plate")
    if not crest:
        return pair(plates)
    crown = Form()
    dome = shell(0.0939, 0.002, 0.092, 0.007, 0.030)
    for lean, tall in ((-15, 0.42), (0, 0.24), (15, 0.42)):
        places = [dome(np.array([lean * 0.45]), np.array([0.74]))[0], dome(np.array([lean * 1.1]), np.array([tall]))[0]]
        path = curve([places[0], (places[0] + places[1]) / 2 + (0.003, 0.003, 0), places[1]], 5) + (0.002, 0.001, 0)
        crown.merge(sweep(path, [0.004, 0.0085, 0.0075, 0.0045, 0.001], "trim", (1, 0.6, 0), 0.55, [(1, 0), (0, 1), (-1, 0), (0, -1)]))
    crown.merge(ball(0.0085, "glow", dome(np.array([0.0]), np.array([0.80]))[0] + (0.001, 0, 0), (0.6, 1.1, 1), 8, 4, 0.85))
    return pair(plates, Piece(crown.moved(scale=size), "arm_r", PAULDRON))


def sleeves(bulk, stuff="cloth", shoulder=1.0):
    """Cloth that gathers at the elbow, where plates leave it uncovered. A smaller [shoulder] stays
    under a mantle, which would let a raised arm through."""
    rows = Profile([(0.050, 0.015, 0.018), (0.040, 0.036 * bulk, 0.040 * bulk), (-0.01, 0.054 * bulk, 0.058 * bulk), (-0.10, 0.055 * bulk, 0.058 * bulk), (-0.20, 0.047 * bulk, 0.050 * bulk),
                    (-0.28, 0.044 * bulk, 0.047 * bulk), (-0.36, 0.042 * bulk, 0.044 * bulk), (-0.47, 0.034 * bulk, 0.036 * bulk)])

    def surface(degrees, height):
        slim = np.interp(height, [-0.17, -0.09], [1.0, shoulder])
        width, depth = (row * slim for row in rows(height))
        lean = np.radians(degrees)
        folds = 0.0032 * np.sin(height * 175 + np.sin(lean) * 2.2 + np.cos(lean * 2)) * np.interp(height, [-0.45, -0.30, -0.12, -0.05], [0.2, 1, 0.8, 0])
        return around(degrees, width + folds, depth + folds, height)
    form = wrap(Pattern(np.linspace(-180, 180, 13), np.linspace(-0.47, 0.050, 20), stuff), surface)
    return pair(Piece(form, "arm_r", SLEEVE))


def elbows(bulk):
    """A cup over the point of the elbow, with a wing at the outside."""
    b = bulk
    form = Form()

    def cup(degrees, along):
        # 0 is the point of the elbow, at the back.
        height = 0.050 - 0.098 * along
        bulge = np.sin(np.pi * np.clip(along, 0, 1)) ** 0.7
        reach = 0.049 * b + 0.011 * bulge + 0.010 * bulge**2 * bump(degrees, 0, 34)
        angle = np.radians(degrees)
        return np.stack([np.sin(angle) * reach, height, np.cos(angle) * reach], axis=-1)
    stuff = lambda _u, v: "trim" if v < 0.13 or v > 0.87 else "metal"
    form.merge(wrap(Pattern(np.linspace(-118, 118, 15), np.array([0, 0.13, 0.32, 0.5, 0.68, 0.87, 1.0]), stuff), cup, 0.004, back=False))

    def wing(across, along):
        angle = np.pi * (0.12 + 0.76 * across)
        reach = 0.018 + along * (0.040 + 0.010 * np.sin(across * np.pi * 5) ** 2)
        return np.stack([0.056 * b + 0.010 * along, np.cos(angle) * reach, 0.012 + np.sin(angle) * reach], axis=-1)
    form.merge(wrap(Pattern(np.linspace(0, 1, 11), np.array([0, 0.5, 0.8, 1.0]), lambda _u, v: "trim" if v > 0.8 else "metal"), wing, 0.005))
    return pair(Piece(form, "fore_r", FORE, "plate"))


def bracers(bulk):
    """From the wrist to below the elbow, with a wide cuff. They roll with the hand."""
    b = bulk
    form = Form()
    arm = Profile([(-0.236, 0.036 * b, 0.040 * b), (-0.20, 0.035 * b, 0.039 * b), (-0.14, 0.041 * b, 0.045 * b), (-0.045, 0.049 * b, 0.052 * b)])

    def bracer(degrees, height):
        width, depth = arm(height)
        return around(degrees, width + 0.004 * bump(np.abs(degrees), 90, 12), depth, height)
    form.merge(wrap(Pattern(np.linspace(-180, 180, 15), banded(-0.045, -0.236, 5), _border(-0.045, -0.236)), bracer, lift=_raised(-0.045, -0.236, by=0.002)))
    cuff = Profile([(-0.212, 0.039 * b, 0.043 * b), (-0.18, 0.043 * b, 0.048 * b), (-0.13, 0.053 * b, 0.059 * b), (-0.088, 0.066 * b, 0.072 * b)])

    def flared(degrees, along):
        # Longer on the outside of the arm, where it ends in a point.
        height = -0.212 + (0.100 + 0.030 * np.clip(np.sin(np.radians(degrees)), 0, 1) ** 3) * along
        width, depth = cuff(height)
        return around(degrees, width, depth, height)
    form.merge(wrap(Pattern(np.linspace(-180, 180, 17), np.array([0, 0.12, 0.5, 0.87, 0.89, 1.0]), lambda _u, v: "trim" if v > 0.88 or v < 0.12 else "metal"),
                    flared, 0.004, "under", lambda _u, v: np.where(v > 0.88, 0.0022, 0.0)))
    return pair(Piece(form, "fore_r", ROLL, "plate"))
