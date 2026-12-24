"""A hood that lies on the back. It belongs over a mantle or a cape."""
import numpy as np

from kit.body.skin import TORSO
from kit.shapes.form import Profile, around
from kit.shapes.patch import Pattern, lines, wrap
from kit.shapes.piece import Piece


def lowered(bulk, stuff="cloth", inside="lining", border="trim", deep=0.250, open_to=24.0, full=1.0):
    """It rises around the neck, turns over at its rim and hangs down behind in a soft point. In front
    it is open for so many degrees to each side. [full] is how much cloth there is: a flatter one
    leaves room for a braid that lies on it."""
    b = bulk
    rows = Profile([(0.0, 0.082, 0.446, 0.0), (0.22, 0.104, 0.490, 0.0), (0.34, 0.128, 0.502, 0.05), (0.50, 0.158, 0.486, 0.25), (0.75, 0.178, 0.466, 0.70), (1.0, 0.180, 0.444, 1.0)])

    def surface(degrees, along):
        radius, height, hang = rows(np.clip(along, 0, 1))
        behind = (0.5 - 0.5 * np.cos(np.radians(degrees))) ** 2.2
        point = np.clip(1 - np.abs(degrees - 180) / 70, 0, 1) ** 1.4
        folds = 0.006 * np.sin(np.radians(degrees) * 7) * hang + 0.010 * np.sin(np.radians(degrees) * 3 + along * 5) * np.clip(along - 0.3, 0, 1) * behind
        low = height - hang * behind * (deep * 0.62 + deep * 0.38 * point) + 0.030 * (2 * full - 1) * np.sin(np.clip(along / 0.34, 0, 1) * np.pi / 2) * behind
        belly = 0.066 * full * behind * np.sin(np.clip(along, 0, 1) * np.pi) ** 0.8
        lies = (0.010 + 0.085 * full) * behind * np.clip(along * 2 - 0.6, 0, 1) # on what is below it
        return around(degrees, radius * b + folds + belly * 0.4 + lies * 0.3, radius * 0.84 * b + folds + belly + lies, low, 0.012 + 0.012 * behind)

    def made(_degrees, along):
        return inside if along < 0.30 else border if along < 0.37 else stuff
    form = wrap(Pattern(np.linspace(open_to, 360 - open_to, 41), lines(0, 1, 13, 0.30, 0.37, 0.94), made), surface, 0.006, inside, lambda _u, v: np.where((v > 0.295) & (v < 0.375), 0.0025, 0.0))
    return [Piece(form, "torso", TORSO)]
