"""What a smith wears: a leather apron in long tails, rolled-up sleeves, thick gloves, one large
shoulder guard and tools at the belt."""
import numpy as np

from kit.body.skin import PAULDRON, ROLL, SLEEVE, SPINE, TORSO, hanging
from kit.parts.robes import bodice
from kit.shapes.form import RIBBON, Form, Profile, around, ball, bump, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece, pair


def bib(outline, stuff="hide", border="trim", straps="leather"):
    """The upper part of an apron, on straps that cross behind the back."""
    surface, _ = bodice(outline, out=0.021, low=0.0, top=0.452)

    def front(across, along):
        height = 0.03 + along * 0.335
        half = np.interp(height, [0.03, 0.15, 0.24, 0.365], [82, 70, 50, 33])
        return surface(across * half, height / 0.452)
    vs, us = lines(0, 1, 13, 0.945, 0.925), lines(-1, 1, 21, -0.93, 0.93)
    form = wrap(Pattern(us, vs, lambda u, v: border if v > 0.945 or abs(u) > 0.93 and v > 0.05 else stuff), front, 0.008, stuff, lambda u, v: np.where((v > 0.94) | (np.abs(u) > 0.93), 0.0025, 0.0))
    pocket = lambda across, along: surface(across * 17 + 2, (0.215 + along * 0.085 - 0.010 * np.abs(across) * (along < 0.2)) / 0.452) + (0, 0, -0.009)
    form.merge(wrap(Pattern(lines(-1, 1, 7, -0.88, 0.88), np.array([0, 0.10, 0.5, 0.80, 0.82, 1.0]), lambda u, v: border if v > 0.81 else stuff), pocket, 0.004, back=False, shade=0.93))
    bands, metal = Form(), Form()
    on = lambda degrees, height, out=0.006: surface(np.array([float(degrees)]), np.array([height / 0.452]))[0] * (1 + out / 0.1, 1, 1 + out / 0.1)
    for side in (-1, 1):
        path = curve([on(30 * side, 0.350, 0.010), (0.076 * side, 0.432, -0.084), (0.084 * side, 0.482, 0.000), (0.066 * side, 0.448, 0.086), on(172 * side, 0.300, 0.010), on(200 * side, 0.160, 0.008), on(222 * side, 0.070, 0.006)], 25)
        bands.merge(sweep(path, np.concatenate([[0.010], np.full(23, 0.0165), [0.010]]), straps, lambda p: (p[0] * 0.7, 0.9 if p[1] > 0.45 else 0.0, p[2]), 0.24, RIBBON))
        metal.merge(ball(0.0125, "trim", on(29.5 * side, 0.348, 0.020), (1, 1, 0.55), 8, 4))
    return [Piece(form, "torso", SPINE), Piece(bands, "torso", SPINE), Piece(metal, "torso", SPINE)]


def tails(bulk, sheet, panels, stuff="hide", border="trim", inside="hide"):
    """The lower part, split into tails. Each is (degrees at the top, degrees at the hem, half its
    width in degrees, height of its end, how far out it lies)."""
    b = bulk
    rows = Profile([(0.09, 0.106 * b + 0.016, 0.086 * b + 0.018), (0.0, 0.135 * b, 0.115 * b), (-0.14, 0.166 * b, 0.150 * b), (-0.34, 0.206 * b, 0.196 * b, 0.010), (-0.60, 0.236 * b, 0.240 * b, 0.022)])
    result = []
    for number, (above, below, half, low, out) in enumerate(panels):
        def surface(across, along, above=above, below=below, half=half, low=low, out=out):
            # A worn hem: rounded at the corners.
            height = 0.085 + (low - 0.085 + 0.045 * np.abs(across) ** 3) * along
            width, depth, back = rows(height)
            swell = out + 0.010 * (1 - across**2) * along + 0.004 * np.sin(across * 5 + number) * along
            return around(above + (below - above) * along + across * half * (1 - 0.10 * along), width + swell, depth + swell, height, back)

        def made(across, along):
            return border if along > 0.972 or abs(across) > 0.93 else stuff
        form = wrap(Pattern(lines(-1, 1, 11, -0.93, 0.93), lines(0, 1, 15, 0.972), made), surface, 0.008, inside, lambda u, v: np.where((v > 0.971) | (np.abs(u) > 0.93), 0.002, 0.0), shade=1.0 - 0.05 * (number % 2))
        studs = Form()
        for across in (-0.80, 0.80):
            for along in (0.30, 0.50, 0.70, 0.88):
                studs.merge(ball(0.0065, "trim", surface(np.array([across]), np.array([along]))[0] * (1.012, 1, 1.012), (1, 1, 1), 6, 4))
        result += [Piece(form, "hips", hanging(sheet)), Piece(studs, "hips", hanging(sheet))]
    return result


def rolled_sleeves(bulk, stuff="cloth", bare="skin"):
    """To the elbow, where they are rolled up. The forearm is bare."""
    b = bulk
    skin = Profile([(-0.18, 0.040 * b, 0.044 * b), (-0.24, 0.041 * b, 0.045 * b), (-0.28, 0.041 * b, 0.044 * b), (-0.33, 0.045 * b, 0.049 * b), (-0.40, 0.040 * b, 0.044 * b), (-0.50, 0.027 * b, 0.031 * b)])
    rows = Profile([(0.050, 0.015, 0.018), (0.040, 0.039 * b, 0.043 * b), (-0.01, 0.060 * b, 0.064 * b), (-0.10, 0.063 * b, 0.067 * b), (-0.18, 0.057 * b, 0.061 * b), (-0.235, 0.055 * b, 0.059 * b)])

    def sleeve(degrees, height):
        width, depth = rows(height)
        lean = np.radians(degrees)
        folds = 0.0045 * np.sin(height * 130 + np.sin(lean) * 2.2 + np.cos(lean * 2)) * np.interp(height, [-0.22, -0.16, -0.05], [0.5, 1, 0])
        return around(degrees, width + folds, depth + folds, height)
    cloth = wrap(Pattern(np.linspace(-180, 180, 17), np.linspace(-0.235, 0.050, 15), stuff), sleeve)
    for low, wide, thick, shade in ((-0.222, 0.060, 0.0135, 0.92), (-0.244, 0.057, 0.0125, 1.04)):
        angle = np.linspace(0, 2 * np.pi, 17)[:-1]
        path = np.stack([np.sin(angle) * wide * b, low + 0.004 * np.sin(angle * 2 + low * 90), np.cos(angle) * (wide + 0.004) * b], axis=-1)
        cloth.merge(sweep(path, thick, stuff, (0, 1, 0), 1.2, shade=shade, loop=True))
    arm = wrap(Pattern(np.linspace(-180, 180, 15), np.linspace(-0.50, -0.18, 14), bare), lambda degrees, height: around(degrees, *skin(height), height))
    return pair(Piece(cloth, "arm_r", SLEEVE), Piece(arm, "arm_r", SLEEVE))


def work_gloves(bulk, stuff="hide", border="trim", strap="leather"):
    """The wide, stiff ends of thick gloves, with a strap around the wrist. Wear them over hands()."""
    b = bulk
    rows = Profile([(-0.240, 0.040 * b, 0.044 * b), (-0.215, 0.039 * b, 0.043 * b), (-0.18, 0.046 * b, 0.050 * b), (-0.13, 0.062 * b, 0.067 * b), (-0.085, 0.074 * b, 0.080 * b)])

    def surface(degrees, height):
        width, depth = rows(height)
        dent = 0.003 * np.sin(np.radians(degrees) * 3 + height * 40) * smooth_in(height)
        return around(degrees, width + dent, depth + dent, height + 0.010 * np.sin(np.radians(degrees)) * smooth_in(height))
    smooth_in = lambda height: np.clip((height + 0.21) / 0.12, 0, 1)
    form = wrap(Pattern(np.linspace(-180, 180, 21), np.array([-0.240, -0.215, -0.19, -0.165, -0.14, -0.115, -0.102, -0.100, -0.085]), lambda _u, v: border if v > -0.101 else stuff), surface, 0.006, "under", lambda _u, v: np.where(v > -0.101, 0.0025, 0.0))
    band = wrap(Pattern(np.linspace(-180, 180, 17), np.array([-0.224, -0.206]), strap), lambda degrees, height: surface(degrees, height) * (1.10, 1, 1.10), 0.004)
    band.merge(ball(0.012, border, (0.048 * b, -0.215, 0.0), (0.5, 1.0, 1.2), 4, 4))
    return pair(Piece(form, "fore_r", ROLL), Piece(band, "fore_r", ROLL))


def shoulder_guard(size=1.0, stuff="iron", border="trim", strap="leather"):
    """One large guard for the left shoulder, of three riveted plates, with a wall that keeps
    sparks off the neck, and the strap that holds it."""
    form, rivets = Form(), Form()

    def shell(low, high, radius, flare):
        def surface(degrees, along):
            along = np.maximum(along, 0.0)
            height = low + (high - low) * along
            round_ = np.sqrt(np.clip(1 - np.clip(height / 0.100, 0, 1) ** 2, 0, 1))
            edge = np.clip(np.cos(np.radians(degrees * 0.65)), 0, 1)
            reach = radius * round_ + flare * along**1.6
            angle = np.radians(degrees)
            return np.stack([0.012 + np.cos(angle) * reach, height - 0.018 * edge**2 * along, np.sin(angle) * reach * 1.10], axis=-1)
        return surface
    for low, high, radius, flare, count in ((-0.046, -0.118, 0.090, 0.012, 4), (0.002, -0.066, 0.099, 0.012, 4), (0.0999, -0.012, 0.106, 0.012, 8)):
        dome = shell(low, high, radius, flare)
        form.merge(wrap(Pattern(np.linspace(-138, 138, 21), np.concatenate([np.linspace(0, 0.82, count), [0.85, 1.0]]), lambda _u, v: border if v > 0.84 else stuff), dome, 0.007, "under", lambda _u, v: np.where(v > 0.84, 0.0032, 0.0), back=low < 0.05))
        for degrees in (-100, -60, -20, 20, 60, 100):
            rivets.merge(ball(0.0072, "metal", dome(np.array([float(degrees)]), np.array([0.76]))[0] + (0.002, 0.002, 0), (1, 1, 1), 6, 4))

    def wall(across, along):
        angle = np.radians(across * 104)
        reach = 0.092 - 0.012 * along
        return np.stack([0.004 - np.cos(angle) * reach, 0.050 + along * (0.116 - 0.062 * across**2) - 0.030 * across**2, np.sin(angle) * (0.112 + 0.014 * along)], axis=-1)
    form.merge(wrap(Pattern(np.linspace(-1, 1, 13), np.array([0, 0.3, 0.6, 0.84, 0.87, 1.0]), lambda _u, v: border if v > 0.86 else stuff), wall, 0.007, stuff, lambda _u, v: np.where(v > 0.86, 0.003, 0.0)))
    plates = Piece(form.moved(scale=size), "arm_r", PAULDRON, "plate")
    result = [plates.mirrored(), Piece(rivets.moved(scale=size), "arm_r", PAULDRON).mirrored()]
    path = curve([(-0.120, 0.420, -0.082), (-0.060, 0.372, -0.136), (0.030, 0.300, -0.150), (0.112, 0.230, -0.100), (0.140, 0.205, 0.000), (0.100, 0.240, 0.098), (0.000, 0.320, 0.124), (-0.080, 0.390, 0.106), (-0.125, 0.425, 0.070)], 33)
    band = sweep(path, np.concatenate([[0.008], np.full(31, 0.0145), [0.008]]), strap, lambda p: (p[0], 0, p[2]), 0.26, RIBBON)
    return result + [Piece(band, "torso", TORSO)]


def tongs(at=(0.150, 0.045, 0.040), length=0.30, stuff="iron"):
    """Hang from the belt."""
    at, form = np.array(at), Form()
    for side in (-1, 1):
        path = curve([at + (0.004, 0.020, 0.010 * side), at + (0.012, -length * 0.35, 0.020 * side), at + (0.020, -length * 0.66, 0.002 * side), at + (0.024, -length * 0.82, -0.022 * side), at + (0.028, -length, -0.003 * side)], 13)
        form.merge(sweep(path, np.interp(np.linspace(0, 1, 13), [0, 0.6, 0.7, 1], [0.0055, 0.0065, 0.0085, 0.0050]), stuff, (1, 0, 0), 0.8))
    return form.merge(ball(0.0105, "trim", at + (0.021, -length * 0.66, 0), (1, 1, 1), 8, 5))
