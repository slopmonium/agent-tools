"""Tells whether a walk or run tips from side to side. The hips go over the foot that carries, and the spine makes
up for it, so the head hardly goes further than they do. If it does, the figure tips like a metronome."""
import numpy as np

from kit.moves.sheet import Sheet, at_rest, placed

SEEN = 0.05 ## metres from one side to the other that a head may go in any case
FURTHER = 1.2 ## how many times as far as the hips it may go beyond that


def look(rig, action):
    """How far hips and head go from one side to the other, in metres."""
    sheet = Sheet(rig, action)
    places = []
    with at_rest(rig):
        for row in range(len(sheet)):
            sheet.show(row)
            places.append([place[0, 3] for place in placed(rig, ("hips", "head"))])
    return tuple(float(way) for way in np.ptp(places, axis=0))


def told(ways):
    """What is wrong, or else nothing."""
    hips, head = ways
    return [f"the head goes {head * 100:.1f} cm from side to side, and the hips only {hips * 100:.1f}"] if head > max(SEEN, FURTHER * hips) else []
