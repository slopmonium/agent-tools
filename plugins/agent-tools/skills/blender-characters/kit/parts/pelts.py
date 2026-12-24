"""The whole skin of a wolf: worn over shoulders and back, its head as a hood, its forelegs tied in front."""
import numpy as np

from kit.body.skin import HEAD, TORSO, hanging
from kit.parts import cloth, furs, head
from kit.shapes.form import Form, Profile, around, ball, bump, curve, sweep, unit
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece

TUFT = [(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, -0.5)]


def pelt_sheet(bulk, length=0.72):
    return cloth.cape_sheet(bulk, length)


def _hang(bulk, length):
    """The skin's surface: degrees from the front, and 0 at the neck to 1 at the hem."""
    b = bulk
    rows = Profile([(0.470, 0.092 * b, 0.080 * b, 0.012), (0.43, 0.158 * b, 0.112 * b, 0.014), (0.35, 0.196 * b, 0.136 * b, 0.016), (0.12, 0.204 * b, 0.156 * b, 0.024),
                    (-0.12, 0.216 * b, 0.186 * b, 0.034), (-0.36, 0.226 * b, 0.206 * b, 0.046), (-0.62, 0.226 * b, 0.216 * b, 0.056)])
    top, hem = 0.470, 0.36 - 0.96 * length

    def surface(degrees, along):
        behind = np.cos(np.radians(np.asarray(degrees) - 180))
        # A skin is narrow at the waist and longest where the tail begins.
        reach = top + (hem - 0.10 * np.clip(behind, 0, 1) ** 6 + 0.12 * (1 - np.clip(behind, 0, 1)) - top) * along
        width, depth, back = rows(reach)
        fold = 1 + cloth.pleats(degrees, 6, 1.1) * (0.010 + 0.070 * np.clip(along, 0, 1) ** 1.2)
        return around(degrees, width * fold, depth * fold, reach, back)
    return surface


def pelt(bulk, sheet, length=0.72, stuff="fur", dark="ridge", inside="under", seed=8):
    """Hangs from the shoulders on the sheet of a cape, shaggy all over, and ends in a tail."""
    surface, chance = _hang(bulk, length), np.random.default_rng(seed)
    edge = lambda along: np.interp(along, [0, 0.12, 0.35, 0.65, 1.0], [70, 88, 108, 122, 112]) # how far around it reaches
    skin = lambda across, along: surface(180 + np.asarray(across) * (180 - edge(along)), along)
    made = lambda across, _along: dark if abs(across) < 0.16 else stuff
    form = wrap(Pattern(lines(-1, 1, 27, -0.16, 0.16), np.linspace(0, 1, 13), made), skin, 0.010, inside, lambda _u, v: 0.006 * np.sin(np.asarray(v) * 40) ** 2)
    # Smooth like a toy's fur, with a few locks in groups, and ragged where it ends.
    for along, groups, long in ((0.24, 4, 0.13), (0.42, 5, 0.13), (0.60, 4, 0.14), (0.78, 5, 0.14)):
        for group in range(groups):
            middle = (group + 0.5 + chance.uniform(-0.2, 0.2)) / groups * 1.7 - 0.85
            for step in (-1, 0, 1):
                form.merge(_lock(skin, middle + step * 0.085, along - 0.018 * abs(step), long * (1.0 - 0.28 * abs(step)), 0.021, dark if abs(middle + step * 0.085) < 0.17 else stuff, chance, 0.007))
    for number in range(23):
        across = np.clip((number + chance.uniform(-0.2, 0.2)) / 22 * 2 - 1, -1, 1)
        form.merge(_lock(skin, across, 0.965, chance.uniform(0.11, 0.19), 0.027, dark if abs(across) < 0.17 else stuff, chance))
    for side in (-1, 1):
        for along in np.linspace(0.22, 0.92, 10):
            form.merge(_lock(skin, side * 0.985, along, chance.uniform(0.09, 0.14), 0.022, stuff, chance, 0.004, side * 0.55))
    return [Piece(form, "torso", hanging(sheet)), Piece(_tail(surface, stuff, dark, chance), "torso", hanging(sheet)), Piece(_collar(bulk, stuff), "torso", TORSO)]


def _lock(skin, across, along, long, wide, stuff, chance, off=0.002, aside=0.0):
    """A pointed lock of fur that lies on the skin."""
    at, below = skin(np.array([across, across]), np.array([along - 0.03, along]))
    out, down = unit((at - (0, at[1], 0.02)) * (1, 0, 1)), unit(below - at)
    side = np.cross(down, out) * (aside + chance.uniform(-0.22, 0.22))
    path = curve([at, at + (down + side) * long * 0.5 + out * off, at + (down + side * 1.4) * long + out * off * 0.6], 6)
    return sweep(path, wide * chance.uniform(0.85, 1.15) * np.array([0.7, 1.0, 0.95, 0.70, 0.36, 0.02]), stuff, out, 0.30, TUFT, shade=chance.uniform(0.95, 1.05))


def _tail(surface, stuff, dark, chance):
    start = surface(np.array([180.0]), np.array([0.90]))[0] + (0, 0, 0.012)
    path = curve([start, start + (0.0, -0.09, 0.034), start + (0.014, -0.20, 0.044), start + (0.0, -0.31, 0.034)], 10)
    form = sweep(path, np.array([0.020, 0.034, 0.045, 0.052, 0.055, 0.053, 0.046, 0.034, 0.018, 0.002]), stuff, (0, 0, 1), 0.85)
    for step, count in ((3, 5), (5, 6), (7, 6)):
        for turn in range(count):
            angle = np.radians(turn * 360 / count + step * 37)
            way = np.array([np.sin(angle), 0.0, np.cos(angle)])
            root = path[step] + way * 0.036
            line = curve([root, root + way * 0.020 + (0, -0.050, 0), root + way * 0.008 + (0, -0.115 * chance.uniform(0.85, 1.2), 0)], 6)
            form.merge(sweep(line, 0.024 * np.array([0.7, 1.0, 0.95, 0.70, 0.36, 0.02]), dark if step > 6 else stuff, way, 0.4, TUFT, shade=chance.uniform(0.95, 1.05)))
    return form


def _collar(bulk, stuff):
    """Thick fur around the shoulders, which covers where the skin begins."""
    b = bulk
    path = curve([(0.112 * b, 0.440, -0.056), (0.150 * b, 0.446, 0.000), (0.128 * b, 0.462, 0.064), (0.0, 0.470, 0.096), (-0.128 * b, 0.462, 0.064), (-0.150 * b, 0.446, 0.000), (-0.112 * b, 0.440, -0.056)], 21)
    thick = np.interp(np.linspace(0, 1, 21), [0, 0.15, 0.5, 0.85, 1], [0.024, 0.038, 0.042, 0.038, 0.024])
    return furs.roll(path, thick, lambda p: (p[0], 0.10, p[2] - 0.01), lambda p: (p[0] * 1.5, -1, p[2]), 12, stuff, long=1.7)


def forelegs(bulk, stuff="fur", dark="ridge", bone="bone", cord="accent"):
    """They come over the shoulders, cross on the chest and are tied there."""
    b, fur, claws, tie = bulk, Form(), Form(), Form()
    chest = -0.112 * b
    for side in (-1, 1):
        lies = 0.016 if side > 0 else 0.0
        path = curve([(0.120 * b * side, 0.448, 0.010), (0.112 * b * side, 0.424, -0.066 * b), (0.066 * b * side, 0.368, chest - 0.018 - lies * 0.5), (0.0, 0.305, chest - 0.032 - lies), (-0.040 * b * side, 0.252, chest - 0.026 - lies * 0.6), (-0.062 * b * side, 0.205, chest - 0.014)], 15)
        share = np.linspace(0, 1, 15)
        fur.merge(sweep(path, np.interp(share, [0, 0.2, 0.6, 0.8, 0.92, 1], [0.030, 0.036, 0.024, 0.024, 0.030, 0.012]), stuff, lambda p: (p[0] * 1.2, 0.05, p[2]), 0.46, shade=1.0 if side > 0 else 0.92))
        for step in (3, 6, 9):
            for edge in (-1, 1):
                ahead = unit(path[step + 1] - path[step])
                out = unit(path[step] * (1.2, 0, 1))
                across = np.cross(ahead, out) * edge
                root = path[step] + across * 0.018 + out * 0.004
                fur.merge(sweep(curve([root, root + across * 0.014 + ahead * 0.026 + out * 0.004, root + across * 0.018 + ahead * 0.056], 5), 0.013 * np.array([0.5, 1.0, 0.85, 0.45, 0.02]), dark if step < 5 else stuff, out, 0.5, TUFT, shade=1.05))
        ahead, across = unit(path[-1] - path[-3]), np.array([1.0, 0.0, 0.0])
        for toe in (-1, 0, 1):
            root = path[-2] + across * toe * 0.013 + ahead * 0.010 + (0, 0, -0.006)
            claws.merge(sweep(curve([root, root + ahead * 0.016 + (0, 0, -0.005), root + ahead * 0.030 + (0, 0, 0.002)], 5), 0.0055 * np.array([0.7, 1, 0.8, 0.45, 0.03]), bone, (0, 0, -1)))
    knot = np.array([0.0, 0.305, chest - 0.056])
    tie.merge(ball(0.017, cord, knot, (1.2, 1.0, 0.7), 8, 5))
    for way, low in ((-1, 0.110), (1, 0.085)):
        tie.merge(sweep(curve([knot, knot + (0.020 * way, -0.030, -0.010), knot + (0.026 * way, -low, -0.002)], 6), 0.009 * np.array([0.5, 0.9, 1, 1.05, 1.1, 0.3]), cord, (0, 0, -1), 0.25, TUFT, shade=0.94))
    return [Piece(fur, "torso", TORSO), Piece(claws, "torso", TORSO, "plate"), Piece(tie, "torso", TORSO)]


## From the nose over the brow to the nape, in chin coordinates: how far back, the ridge's height,
## half the width, the lower edge, and how boxy it is.
SKULL = [(0.00, -0.222, 0.232, 0.013, 0.207), (0.06, -0.216, 0.241, 0.023, 0.200), (0.16, -0.190, 0.246, 0.030, 0.197), (0.30, -0.152, 0.251, 0.038, 0.198), (0.40, -0.124, 0.268, 0.058, 0.200),
         (0.50, -0.092, 0.290, 0.090, 0.192), (0.62, -0.046, 0.301, 0.118, 0.168), (0.76, 0.018, 0.298, 0.130, 0.140), (0.88, 0.080, 0.272, 0.126, 0.108), (0.96, 0.126, 0.215, 0.110, 0.080), (1.00, 0.140, 0.165, 0.098, 0.060)]
_ROWS = Profile(SKULL)


def _skull(degrees, along):
    """0 is the ridge, 90 the lower edge on the right."""
    back, high, wide, low = _ROWS(along)
    angle = np.radians(degrees)
    up = np.sign(np.cos(angle)) * np.abs(np.cos(angle)) ** 0.75
    turned = np.abs(degrees)
    socket = 0.011 * bump(turned, 52, 17) * bump(along, 0.425, 0.050)
    brow = 0.009 * bump(turned, 46, 20) * bump(along, 0.500, 0.045)
    furrow = 0.006 * bump(turned, 0, 9) * bump(along, 0.50, 0.09)
    swell = 1 + (brow - socket) / np.maximum(wide, 0.02)
    return np.stack([np.sin(angle) * wide * swell, low + (high - low) * up * (1 + (brow - furrow - socket) * 3), back], axis=-1)


def wolf_hood(stuff="fur", dark="ridge", light="pale", bone="bone", inside="under", ink="ink", seed=2):
    """The upper half of its head over the crown: the muzzle above the forehead, teeth, ears, closed eyes
    and a ruff that falls around the face. Hair may come out from under it."""
    chance = np.random.default_rng(seed)

    def made(degrees, along):
        turned = abs(degrees)
        if along < 0.42:
            return dark if turned < 24 else light if turned > 62 else stuff
        return dark if turned < 20 else light if along < 0.50 and 58 < turned < 80 else stuff
    form = wrap(Pattern(lines(-90, 90, 25, -24, 24, -62, 62), np.concatenate([[0.0, 0.02], np.linspace(0.05, 0.38, 8), np.linspace(0.41, 0.54, 6), np.linspace(0.60, 1.0, 9)]), made), _skull, 0.009, inside)
    teeth, face = Form(), Form()
    for side in (-1, 1):
        for along, long in ((0.045, 0.016), (0.075, 0.014), (0.125, 0.034), (0.175, 0.013), (0.215, 0.015), (0.255, 0.014), (0.295, 0.016), (0.335, 0.013)):
            root = _skull(np.array([87.0 * side]), np.array([along]))[0] * (0.94, 1, 1)
            teeth.merge(sweep(curve([root + (0, 0.005, 0), root + (0, -long * 0.5, -0.001), root + (0, -long, 0.003 if long > 0.03 else 0.0)], 4), (0.0072 if long > 0.03 else 0.0056) * np.array([1.0, 0.95, 0.6, 0.02]), bone, (side, 0, 0), 0.8))
        # Eyes that are shut: a dark line that falls toward the nose.
        line = [_skull(np.array([turn * side]), np.array([along]))[0] + np.array([0.004 * side, 0.002, -0.004]) for turn, along in ((38, 0.392), (50, 0.412), (62, 0.440), (66, 0.470))]
        face.merge(sweep(curve(line, 7), 0.0050 * np.array([0.3, 0.8, 1.0, 1.1, 1.0, 0.7, 0.05]), ink, lambda p: (p[0], 0.05, -0.12), 0.6))
        nostril = _skull(np.array([40.0 * side]), np.array([0.01]))[0]
        face.merge(ball(0.0075, ink, nostril + (0, -0.004, -0.001), (1.2, 0.9, 0.8), 6, 4))
        form.merge(_ear(side, stuff, dark, light))
    face.merge(ball(0.0165, ink, (0, 0.228, -0.219), (1.15, 0.85, 0.75), 8, 5))
    for along, turn, long in ((0.60, 0, 0.060), (0.66, 16, 0.060), (0.74, 0, 0.080), (0.80, 40, 0.085), (0.84, 60, 0.085), (0.86, 18, 0.095), (0.92, 0, 0.110)):
        for side in (-1, 1) if turn else (1,):
            at, ahead = _skull(np.array([turn, turn + 1.0]) * side, np.array([along, min(along + 0.05, 1.0)]))
            out, down = unit(at - (0, 0.17, 0.02)), unit(ahead - at)
            path = curve([at, at + down * long * 0.5 + out * 0.012, at + down * long + out * 0.002 + (0, -0.014, 0)], 6)
            form.merge(sweep(path, 0.024 * np.array([0.7, 1.0, 0.95, 0.70, 0.36, 0.02]), dark if turn < 20 else stuff, out, 0.30, TUFT))
    for side in (-1, 1): # the ruff
        for along, long, lean in ((0.46, 0.050, -0.2), (0.53, 0.080, -0.1), (0.60, 0.105, 0.0), (0.68, 0.115, 0.1), (0.77, 0.110, 0.2), (0.87, 0.100, 0.3)):
            root = _skull(np.array([84.0 * side]), np.array([along]))[0]
            out = unit(root * (1, 0, 0.6))
            path = curve([root, root + out * 0.016 + (0, -long * 0.45, lean * 0.03), root + out * 0.008 + (0, -long, lean * 0.08)], 6)
            form.merge(sweep(path, 0.0215 * np.array([0.6, 1.0, 0.95, 0.72, 0.38, 0.02]), light if along < 0.50 else stuff, out, 0.45, TUFT, shade=chance.uniform(0.92, 1.08)))
    return [Piece(head.placed(each), "head", HEAD, *kind) for each, kind in ((form, ()), (teeth, ("plate",)), (face, ()))]


def _ear(side, stuff, dark, light):
    """It stands up and looks forward and out."""
    root = np.array([0.074 * side, 0.284, -0.022])
    tip = root + np.array([0.034 * side, 0.108, 0.006])
    look = unit(np.array([0.45 * side, 0.10, -1.0]))
    path = curve([root - (0, 0.020, 0), root + (0.008 * side, 0.026, 0.0), root + (0.024 * side, 0.070, 0.002), tip], 9)
    cup = [(-1.0, 0.35), (-0.55, -0.35), (0.0, -0.60), (0.55, -0.35), (1.0, 0.35), (0.62, 0.10), (0.0, -0.12), (-0.62, 0.10)]
    form = sweep(path, 0.040 * np.array([0.85, 1.0, 1.02, 0.96, 0.84, 0.66, 0.44, 0.22, 0.02]), stuff, look, 0.62, cup, shade=0.98)
    inner = path[:8] + look * 0.001
    form.merge(sweep(inner, 0.025 * np.array([0.8, 1.0, 1.0, 0.94, 0.80, 0.60, 0.36, 0.03]), light, look, 0.18, TUFT, shade=0.86))
    form.merge(sweep(curve([tip - (0.006 * side, 0.030, 0), tip - (0.002 * side, 0.004, 0), tip + (0.006 * side, 0.016, 0.002)], 5), 0.012 * np.array([0.6, 1, 0.8, 0.4, 0.02]), dark, look, 0.5, TUFT))
    return form
