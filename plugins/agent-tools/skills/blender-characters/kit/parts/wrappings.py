"""Strips of cloth wound around bare arms, and what is left of torn trousers."""
import numpy as np

from kit.parts import limbs
from kit.shapes.form import Form, curve, sweep
from kit.shapes.piece import pair

FLAT = [(-1.0, 0.0), (0.0, 1.0), (1.0, 0.0), (0.0, -1.0)]


def arm_wraps(bulk, start=-0.21, end=-0.50, turns=8, stuff="pale", out=0.0035, step=0.0050, lean=0.5):
    """From one place along the arm to another, see limbs.arm. Each strip lies over the one before."""
    def turned(degrees, place):
        share = (np.asarray(place) - start) / (end - start)
        return (share * turns + lean * np.sin(np.radians(degrees) - 0.5)) % 1.0

    def ease(degrees, place):
        return out + step * (1 - turned(degrees, place)) ** 1.5
    piece = limbs.sleeve(bulk, ease, start, end, stuff, "under", 0.0, rows=turns * 5)
    return pair(piece)


def torn_hem(bulk, at=-0.60, long=0.075, count=13, stuff="under", room=0.016, seed=4):
    """Rags that hang from the hem of torn trousers, at a place along the leg, see limbs.leg."""
    chance, surface, form = np.random.default_rng(seed), limbs.leg(bulk), Form()
    for number in range(count):
        degrees = 360 * (number + chance.uniform(-0.2, 0.2)) / count - 180
        reach = long * chance.uniform(0.45, 1.25)
        places = [surface(np.array([degrees + turn]), np.array([at + 0.030 - (reach + 0.030) * share]), np.array([room * (1 + 0.25 * share)]))[0] for share, turn in ((0, 0), (0.45, 2), (0.8, 4), (1, chance.uniform(-6, 12)))]
        path = curve(places, 6)
        middle = np.array([0.085 * bulk, 0, 0])
        form.merge(sweep(path, np.array([0.022, 0.024, 0.021, 0.015, 0.008, 0.001]) * chance.uniform(0.8, 1.15), stuff, lambda p: (p - middle) * (1, 0, 1), 0.16,
                         FLAT, shade=0.88 + 0.14 * chance.random()))
    return form


def tears(bulk, places, room=0.024, bare="skin", stuff="under"):
    """Slits that show the skin: places are degrees around the leg, how far along, and half the length."""
    surface, form, middle = limbs.leg(bulk), Form(), np.array([0.085 * bulk, 0, 0])
    away = lambda p: (p - middle) * (1, 0, 1)
    for degrees, along, half in places:
        turns, lean = np.linspace(-1, 1, 7), 0.010 * np.linspace(-1, 1, 7)
        path = surface(degrees + turns * half, along + lean, np.full(7, room))
        wide = np.array([0.001, 0.0065, 0.0105, 0.0120, 0.0100, 0.0060, 0.001])
        form.merge(sweep(path, wide * 1.45, stuff, away, 0.16, FLAT, shade=0.70), sweep(path + np.array([away(p) / np.linalg.norm(away(p)) * 0.0016 for p in path]), wide, bare, away, 0.10, FLAT))
    return form
