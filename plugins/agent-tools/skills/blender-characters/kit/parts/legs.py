"""What is worn on legs, and the shoes. The legs themselves belong to parts/figure.py."""
from dataclasses import dataclass

import numpy as np

from kit.shapes.form import Form, Profile, around, ball, bump, curve, sweep
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece, pair
from kit.body.skin import ANKLE_CLOTH, SHIN_PLATE, SHOE, THIGH_PLATE


GROUND = -0.47 ## the floor, seen from the knee
## Along the foot: half-width, how high its back rises, and how far out it lies.
FOOT = [(-0.068, 0.004, 0.022, 0.0), (-0.066, 0.016, 0.050, 0.0), (-0.060, 0.026, 0.074, 0.0), (-0.045, 0.036, 0.092, 0.0), (-0.015, 0.041, 0.100, 0.0), (0.030, 0.042, 0.084, 0.0), (0.075, 0.046, 0.062, 0.002), (0.110, 0.045, 0.047, 0.003), (0.140, 0.034, 0.035, 0.002), (0.158, 0.010, 0.022, 0.0)]


def creased(metres=0.0028):
    """The ease of tight trousers for figure.body: folds behind the knees and where the legs begin."""
    def ease(part, degrees, place):
        if part != "leg":
            return np.zeros(np.shape(place))
        behind = 0.5 - 0.5 * np.cos(np.radians(degrees))
        crease = bump(place, -0.452, 0.050) * behind + 0.7 * bump(place, -0.05, 0.05) * (1 - behind)
        return metres * crease * np.sin(place * 150 + np.radians(degrees) * 1.3)
    return ease


def loose(metres=0.024, gathered=-0.62):
    """The ease of wide trousers for figure.body, which bag over boots that begin at [gathered]."""
    def ease(part, degrees, place):
        if part != "leg":
            return np.zeros(np.shape(place))
        lean = np.radians(degrees)
        room = np.interp(place, [gathered - 0.05, gathered, gathered + 0.045, gathered + 0.16, -0.34, -0.18, -0.06, 0.0], [0.0, 0.002, 1.35, 1.0, 0.85, 0.8, 0.45, 0.10])
        folds = 0.22 * np.sin(lean * 5 + np.asarray(place) * 30) * bump(place, gathered + 0.09, 0.07) + 0.20 * bump(place, -0.45, 0.05) * np.sin(np.asarray(place) * 120 + np.cos(lean)) * (0.5 - 0.5 * np.cos(lean))
        return metres * (room + folds)
    return ease


def leg_plates(bulk):
    """Plates on the thigh, a knee cup with a wing, and greaves that show the calf."""
    b = bulk
    thigh, shin = Form(), Form()

    def cuisse(degrees, along):
        height = np.interp(along, [0, 1], [-0.225, -0.385]) - 0.018 * bump(degrees, 0, 50) * (1 - 2 * along)
        width = np.interp(along, [0, 1], [0.076, 0.062]) * b
        return around(degrees, width, width * 1.08 + 0.006 * bump(degrees, 0, 14), height, -0.003)
    thigh.merge(wrap(Pattern(np.linspace(-104, 104, 13), np.array([0, 0.09, 0.11, 0.4, 0.7, 1.0]), lambda _u, v: "trim" if v < 0.10 else "metal"),
                     cuisse, 0.004, lift=lambda _u, v: np.where(v < 0.10, 0.0022, 0.0), back=False))

    def knee(degrees, along):
        bulge = np.sin(np.pi * np.clip(along, 0.0, 1.0)) ** 0.75
        point = bump(degrees, 0, 26)
        reach = 0.052 * b + (0.012 + 0.010 * point) * bulge
        return around(degrees, reach, reach * 1.08, 0.068 - 0.128 * along, -0.004)
    shin.merge(wrap(Pattern(np.linspace(-122, 122, 17), np.array([0, 0.11, 0.3, 0.5, 0.7, 0.89, 1.0]), lambda _u, v: "trim" if v < 0.11 or v > 0.89 else "metal"),
                    knee, 0.004, back=False))

    def wing(across, along):
        angle = np.pi * (0.10 + 0.80 * across)
        reach = 0.020 + along * (0.038 + 0.009 * np.sin(across * np.pi * 5) ** 2)
        return np.stack([0.062 * b + 0.008 * along, 0.004 + np.cos(angle) * reach, -0.010 + np.sin(angle) * reach], axis=-1)
    shin.merge(wrap(Pattern(np.linspace(0, 1, 11), np.array([0, 0.5, 0.8, 1.0]), lambda _u, v: "trim" if v > 0.8 else "metal"), wing, 0.005))

    rows = Profile([(-0.045, 0.053 * b, 0.060 * b, 0.002), (-0.12, 0.057 * b, 0.069 * b, 0.013), (-0.18, 0.055 * b, 0.066 * b, 0.013), (-0.28, 0.043 * b, 0.050 * b, 0.005), (-0.36, 0.039 * b, 0.046 * b, -0.002), (-0.40, 0.043 * b, 0.053 * b, -0.006)])

    def greave(degrees, height):
        width, depth, back = rows(height)
        return around(degrees, width, depth + 0.008 * bump(degrees, 0, 12) * np.interp(height, [-0.38, -0.30, -0.08], [0, 1, 0.6]), height, back)
    vs = np.array([-0.045, -0.057, -0.060, -0.10, -0.15, -0.20, -0.26, -0.32, -0.366, -0.369, -0.385, -0.400])
    stuff = lambda _u, v: "trim" if v > -0.058 or -0.385 < v < -0.368 else "metal"
    shin.merge(wrap(Pattern(np.linspace(-180, 180, 19), vs, stuff), greave, lift=lambda _u, v: np.where((v > -0.058) | ((v < -0.368) & (v > -0.386)), 0.0025, 0.0)))
    return pair(Piece(thigh, "leg_r", THIGH_PLATE, "plate"), Piece(shin, "shin_r", SHIN_PLATE, "plate"))


def sabatons(bulk):
    """Shoes of plates that overlap toward the toes, on a dark sole with a heel."""
    b = bulk
    foot = Profile(FOOT)

    def upper(across, along):
        """[across] goes over the foot from one side of the sole to the other."""
        width, tall, side = foot(along)
        # Each plate starts a little above the end of the one behind it.
        plates = np.interp(along, [0.018, 0.0181, 0.048, 0.0481, 0.078, 0.0781, 0.108, 0.1081, 0.16], [0, 0.005, 0.001, 0.005, 0.001, 0.005, 0.001, 0.004, 0])
        angle = np.pi * across
        x = side - np.cos(angle) * (width * b + plates)
        y = GROUND + 0.018 + np.sin(angle) ** 0.75 * (tall - 0.018 + plates)
        ridge = 0.004 * bump(across, 0.5, 0.08)
        return np.stack([x, y + ridge, -along], axis=-1)
    alongs = np.array([-0.068, -0.066, -0.060, -0.045, -0.015, 0.018, 0.0181, 0.034, 0.048, 0.0481, 0.064, 0.078, 0.0781, 0.094, 0.108, 0.1081, 0.128, 0.146, 0.158])
    stuff = lambda _u, v: "trim" if v > 0.146 or 0.0181 < v < 0.034 else "metal"
    plates = wrap(Pattern(np.linspace(0, 1, 10), alongs, stuff), upper)

    ankle = Profile([(-0.34, 0.036 * b, 0.043 * b, -0.002), (-0.39, 0.036 * b, 0.046 * b, -0.004), (-0.43, 0.034 * b, 0.048, -0.006)])

    def joint(degrees, height):
        w, d, back = ankle(height)
        return around(degrees, w, d, height, back)
    under = wrap(Pattern(np.linspace(-180, 180, 13), np.linspace(-0.43, -0.34, 4), "leather"), joint)
    return pair(Piece(plates, "shin_r", SHOE, "plate"), Piece(_sole(foot, b), "shin_r", SHOE, "plate"), Piece(under, "shin_r", ANKLE_CLOTH))


def _shaft(b):
    """The shape of a boot over calf and ankle: half its width and depth, and how far back it lies."""
    return Profile([(-0.44, 0.035 * b, 0.049 * b, -0.010), (-0.40, 0.0355 * b, 0.045 * b, -0.006), (-0.345, 0.0375 * b, 0.044 * b, 0.000), (-0.28, 0.0455 * b, 0.0525 * b, 0.007), (-0.20, 0.0555 * b, 0.0650 * b, 0.013),
                    (-0.14, 0.0575 * b, 0.0675 * b, 0.013), (-0.08, 0.0540 * b, 0.0605 * b, 0.006), (-0.04, 0.0540 * b, 0.0600 * b, 0.000)])


def boots(bulk, tall=0.30, stuff="leather", cuff="trim"):
    """Soft boots that reach so far up from the ankle, with a border at the top."""
    b = bulk
    foot = Profile(FOOT)

    def upper(across, along):
        width, high, side = foot(along)
        angle = np.pi * across
        return np.stack([side - np.cos(angle) * width * b * 1.04, GROUND + 0.018 + np.sin(angle) ** 0.75 * (high - 0.018), -along], axis=-1)
    shoe = wrap(Pattern(np.linspace(0, 1, 13), np.array([-0.068, -0.066, -0.060, -0.045, -0.015, 0.018, 0.048, 0.078, 0.108, 0.134, 0.150, 0.158]), stuff), upper)
    top = -0.40 + tall
    leg = _shaft(b)

    def shaft(degrees, height):
        width, depth, back = leg(height)
        folds = 0.0035 * np.sin(height * 170 + np.radians(degrees) * 2) * bump(height, -0.37, 0.045)
        return around(degrees, width + folds, depth + folds, height, back)
    heights = np.concatenate([np.linspace(-0.44, top - 0.030, 13), [top - 0.028, top]])
    tube = wrap(Pattern(np.linspace(-180, 180, 17), heights, lambda _u, v: cuff if v > top - 0.029 else stuff), shaft, 0.004, "under", lambda _u, v: np.where(v > top - 0.029, 0.0025, 0.0))
    return pair(Piece(shoe, "shin_r", SHOE), Piece(_sole(foot, b), "shin_r", SHOE, "plate"), Piece(tube, "shin_r", ANKLE_CLOTH))


def _sole(foot, b):
    """With a heel."""
    sole = Form()
    stations = np.array([-0.064, -0.050, -0.012, 0.030, 0.075, 0.112, 0.144, 0.162])
    width, _, side = foot(np.clip(stations, -0.058, 0.158))
    for low, high, chosen in ((GROUND + 0.004, GROUND + 0.021, slice(None)), (GROUND, GROUND + 0.012, slice(0, 3))):
        at, wide, out = stations[chosen], width[chosen] * b + 0.004, side[chosen]
        ring = [(o - w, -a) for w, a, o in zip(wide, at, out)] + [(o + w, -a) for w, a, o in reversed(list(zip(wide, at, out)))]
        n = len(ring)
        points = [(x, y, z) for y in (low, high) for x, z in ring]
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        sole.merge(Form().add(points, faces, "sole").outward())
    return sole


@dataclass(frozen=True)
class Stockings:
    """Legs in stockings of any height, with short trousers above them, for figure.body: give it
    stuff() for its legs, the ease and the borders. Heights are below the hip."""
    end: float
    stuff: str = "stocking"
    border: str = "trim"
    bare: str = "skin"
    top: str = "under"
    short: float = -0.125 ## where the trousers end
    ## Below 1 it leaves room under a long dress.
    thigh: float = 1.0
    BAND = 0.022

    @property
    def borders(self):
        return {"leg": (self.short, self.end, self.end - self.BAND)}

    def made(self, place):
        if place > self.short:
            return self.top
        return self.bare if place > self.end else self.border if place > self.end - self.BAND else self.stuff

    def ease(self, part, _degrees, place):
        if part != "leg":
            return np.zeros(np.shape(place))
        slim = (1 - self.thigh) * 0.068 * np.clip((place + 0.42) / 0.20, 0, 1)
        # A tight border presses a little into the thigh.
        tight = 0.0022 * bump(place, self.end + 0.026, 0.012) - 0.0022 * bump(place, self.end + 0.004, 0.010) + np.where(place < self.end, 0.0012, 0.0)
        return tight + np.where(place > self.short, 0.003, 0.0) - slim


def heels(bulk, lift=0.042, tall=0.0, stuff="leather", cuff="trim", strap=True):
    """Shoes on a heel, for a foot that stands on its ball. With [tall] metres they are boots."""
    b = bulk
    foot = Profile([(-0.060, 0.003, 0.028 + lift, 0.0), (-0.057, 0.014, 0.050 + lift, 0.0), (-0.050, 0.023, 0.062 + lift, 0.0), (-0.035, 0.030, 0.066 + lift, 0.0), (-0.010, 0.033, 0.066 + lift, 0.0), (0.025, 0.033, 0.054 + lift * 0.8, 0.0),
                    (0.060, 0.036, 0.050 + lift * 0.35, 0.002), (0.095, 0.038, 0.044, 0.003), (0.125, 0.031, 0.034, 0.002), (0.148, 0.016, 0.026, 0.001), (0.160, 0.004, 0.018, 0.0)])
    arch = lambda along: lift * (1 - np.clip((np.asarray(along, float) + 0.030) / 0.115, 0, 1) ** 1.3 * 1.0) * np.where(np.asarray(along) > 0.085, 0.0, 1.0)

    def upper(across, along):
        width, high, side = foot(along)
        angle, floor = np.pi * across, GROUND + 0.010 + arch(along)
        return np.stack([side - np.cos(angle) * width * b * 1.04, floor + np.clip(np.sin(angle), 0, 1) ** 0.75 * np.maximum(GROUND + high - floor, 0.004), -along], axis=-1)
    alongs = np.array([-0.060, -0.057, -0.050, -0.035, -0.010, 0.025, 0.045, 0.060, 0.078, 0.095, 0.112, 0.125, 0.138, 0.150, 0.160])
    shoe = wrap(Pattern(np.linspace(0, 1, 13), alongs, stuff), upper)
    # The sole, thin and bent, and the heel under it.
    stations = np.array([-0.058, -0.045, -0.020, 0.010, 0.040, 0.070, 0.095, 0.120, 0.145, 0.161])
    width, _high, side = foot(np.clip(stations, -0.054, 0.156))
    floor = GROUND + arch(stations)
    rim = [(o - w * b * 1.04 - 0.003, f, -a) for a, w, o, f in zip(stations, width, side, floor)] + [(o + w * b * 1.04 + 0.003, f, -a) for a, w, o, f in reversed(list(zip(stations, width, side, floor)))]
    n, half = len(rim), len(stations)
    points = [(x, y + up, z) for up in (0.0, 0.011) for x, y, z in rim]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    faces += [(n - 1 - i, n - 2 - i, i + 1, i) for i in range(half - 1)] + [(i + n, i + 1 + n, n - 2 - i + n, n - 1 - i + n) for i in range(half - 1)]
    sole = Form().add(points, faces, "sole").outward()
    post = sweep([(0, GROUND, 0.038), (0, GROUND + 0.0005, 0.038), (0, GROUND + lift * 0.5, 0.036), (0, GROUND + lift + 0.004, 0.030), (0, GROUND + lift + 0.006, 0.030)], [0.004, 0.0125, 0.0135, 0.0215, 0.010], "sole", (0, 0, 1), 1.0)
    pieces = [Piece(shoe, "shin_r", SHOE), Piece(sole, "shin_r", SHOE, "plate"), Piece(post, "shin_r", SHOE, "plate")]
    if tall:
        top = -0.40 + tall
        leg = Profile([(-0.43, 0.030 * b, 0.037 * b, -0.002), (-0.38, 0.0325 * b, 0.0385 * b, 0.001), (-0.32, 0.037 * b, 0.043 * b, 0.006), (-0.22, 0.047 * b, 0.056 * b, 0.012), (-0.14, 0.052 * b, 0.063 * b, 0.014), (-0.02, 0.050 * b, 0.057 * b, 0.004)])

        def shaft(degrees, height):
            width, depth, back = leg(height)
            peak = 0.022 * bump(degrees, 0, 40) * np.clip((height - top + 0.06) / 0.06, 0, 1)
            folds = 0.0025 * np.sin(height * 170 + np.radians(degrees) * 2) * bump(height, -0.37, 0.035)
            return around(degrees, width + 0.004 + folds, depth + 0.004 + folds, height + peak, back)
        heights = np.concatenate([np.linspace(-0.425, top - 0.018, 12), [top - 0.016, top]])
        pieces.append(Piece(wrap(Pattern(np.linspace(-180, 180, 21), heights, lambda _u, v: cuff if v > top - 0.017 else stuff), shaft, 0.004, "under", lambda _u, v: np.where(v > top - 0.017, 0.002, 0.0)), "shin_r", ANKLE_CLOTH))
    elif strap:
        ring = Profile([(-0.40, 0.034 * b, 0.041 * b, -0.002), (-0.375, 0.032 * b, 0.038 * b, 0.000)])
        band = wrap(Pattern(np.linspace(-180, 180, 17), np.array([-0.392, -0.378]), stuff), lambda degrees, height: around(degrees, ring(height)[0], ring(height)[1], height, ring(height)[2]), 0.004)
        band.merge(ball(0.006, cuff, (0.036 * b, -0.385, 0.0), (0.6, 1, 1), 8, 4))
        pieces.append(Piece(band, "shin_r", ANKLE_CLOTH))
    return pair(*pieces)


def boot_straps(bulk, heights=(-0.17, -0.25, -0.33), stuff="under", metal="trim"):
    """Around the shafts of boots(), with a buckle on the outside of each."""
    b = bulk
    leg = _shaft(b)
    bands, buckles = Form(), Form()
    for number, at in enumerate(heights):
        def surface(degrees, height):
            width, depth, back = leg(height)
            return around(degrees, width + 0.007, depth + 0.007, height + 0.010 * np.cos(np.radians(degrees + 40 * number)), back)
        bands.merge(wrap(Pattern(np.linspace(-180, 180, 19), np.array([at - 0.011, at + 0.011]), stuff), surface, 0.004))
        place = surface(np.array([68.0]), np.array([at]))[0]
        buckles.merge(ball(0.0165, metal, place, (0.55, 0.95, 1.0), 4, 4), ball(0.0085, stuff, place * (1.10, 1, 1.0), (0.6, 1, 1), 4, 4))
    return pair(Piece(bands, "shin_r", ANKLE_CLOTH), Piece(buckles, "shin_r", ANKLE_CLOTH))


def toe_caps(bulk, stuff="metal", border="trim", begin=0.092):
    """Metal over the front of the foot, for boots()."""
    foot = Profile(FOOT)

    def upper(across, along):
        width, high, side = foot(along)
        angle = np.pi * across
        return np.stack([side - np.cos(angle) * (width * bulk * 1.04 + 0.004), GROUND + 0.018 + np.clip(np.sin(angle), 0, 1) ** 0.75 * (high - 0.012), -along * 1.02], axis=-1)
    cap = wrap(Pattern(np.linspace(0, 1, 11), np.array([begin, begin + 0.010, 0.120, 0.138, 0.150, 0.158]), lambda _u, v: border if v < begin + 0.010 else stuff), upper, 0.003, back=False)
    return pair(Piece(cap, "shin_r", SHOE, "plate"))


def shin_guards(bulk, stuff="iron", border="trim", top=-0.065, low=-0.330):
    """One bent plate over the front of each boot, rising to a point below the knee."""
    b = bulk
    leg = _shaft(b)

    def plate(across, along):
        height = top + (low - top) * along + (0.050 * np.clip(1 - np.abs(across), 0, 1) ** 1.2) * (1 - along)
        width, depth, back = leg(height)
        degrees = across * (62 - 20 * along)
        return around(degrees, width + 0.012, depth + 0.012 + 0.010 * bump(degrees, 0, 14), height, back)
    form = wrap(Pattern(lines(-1, 1, 11, -0.86, 0.86), lines(0, 1, 8, 0.06, 0.95), lambda u, v: border if abs(u) > 0.86 or v < 0.06 or v > 0.95 else stuff), plate, 0.006, lift=lambda u, v: np.where((np.abs(u) > 0.85) | (v < 0.07) | (v > 0.94), 0.0025, 0.0), back=False)
    return pair(Piece(form, "shin_r", SHIN_PLATE, "plate"))


def leg_wraps(bulk, top=-0.060, low=-0.400, turns=7, stuff="pale", cord="leather"):
    """Strips of cloth wound around the calves, held by a cord that crosses in front. They go into low boots()."""
    b = bulk
    leg = _shaft(b)
    slant = lambda degrees: 0.5 * np.sin(np.radians(degrees) - 0.5)

    def surface(degrees, along):
        height = low + (top - low) * along
        width, depth, back = leg(np.clip(height, -0.44, -0.04))
        return around(degrees, width - 0.001, depth - 0.001, height, back)
    us, vs = np.linspace(-180, 180, 21), np.linspace(0, 1, turns * 5 + 1)
    u, v = np.meshgrid(us, vs)
    shade = 1.0 - 0.20 * np.clip(((v * turns + slant(u)) % 1.0 - 0.58) / 0.42, 0, 1)
    form = wrap(Pattern(us, vs, stuff), surface, lift=lambda degrees, along: 0.0055 * (1 - (along * turns + slant(degrees)) % 1.0) ** 1.5, shade=shade.ravel())
    cords = Form()
    for way in (-1, 1):
        turn = np.linspace(0, 3 * 360, 49)
        path = np.array([surface(np.array([degrees * way]), np.array([share]))[0] for degrees, share in zip(turn, np.linspace(0.10, 0.94, 49))])
        path[:, [0, 2]] *= 1.10
        cords.merge(sweep(path, 0.0048, cord, lambda p: (p[0], 0, p[2]), 0.8, [(1, 0), (0, 1), (-1, 0), (0, -1)]))
    return pair(Piece(form, "shin_r", ANKLE_CLOTH), Piece(cords, "shin_r", ANKLE_CLOTH))
