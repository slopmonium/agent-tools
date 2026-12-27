"""Walking and running from nothing. The feet follow the ground exactly while they carry weight, and
the body answers: it sinks into each step, leans over the leg it stands on, and turns against it.

    Gait(stride=1.09, reach=0.34).keyed({"hand": [...], "aim": [...]})

What a character is like shows in the numbers. None of them should be near zero: a trunk that glides
along over busy legs looks stiff. Arms are up to the character, with keys as in poses.py that go
round. What hangs from the chest or is held before it is `carried` by it. The left foot lands at the
start of a round and the right one in the middle.

A body looks like one stiff piece while all of it turns at the same moment. `lag` sends the motion
up from the hips to the chest and on to the head, and with `shrug` shoulders go with their arms.
A hip that is too low bends the leg that carries all the time, which looks like creeping.

The stride belongs to the speed it is played at: people take 1.7 to 2.2 steps a second when they walk
and 2.6 to 3.2 when they run. Shorter strides shuffle."""
from dataclasses import dataclass

import numpy as np
from mathutils import Vector

from kit.moves.poses import Keyed, turned, turned_by

HEEL = 0.11 ## how far the heel of an adult is behind the ball of the foot, in metres
PULL = 0.4 ## how much of its speed a foot keeps when it leaves the ground. More would overstretch the leg


@dataclass(frozen=True)
class Gait:
    ## Metres that one round of two steps covers, and frames that it takes.
    stride: float
    last: int = 32
    ## The share of a round that a foot is on the ground. Under a half both are in the air at times.
    stance: float = 0.60
    ## How far ahead of the hips a foot lands, and how far beside the middle.
    reach: float = 0.34
    width: float = 0.075
    ## Of the hips' centre at its mean, and how far it goes up and down.
    height: float = 0.88
    bounce: float = 0.016
    ## When it is lowest, as a share of a round after a foot lands. Later in a run, which has flight.
    lowest: float = 0.06
    sway: float = 0.016
    forward: float = 0.0
    ## Degrees: the hips turn with the legs and the shoulders against them, the free hip drops.
    twist: float = 7.0
    turn: float = 8.0
    drop: float = 3.0
    ## Degrees that the chest bends to the side, over the leg that carries. It takes the head along: more than
    ## about 2, or much sway, and the figure tips from side to side like a metronome.
    bend: float = 1.5
    ## Degrees that hips, chest and head lean, positive is back, and how much the chest nods at a step.
    hips_lean: float = -2.0
    lean: float = -3.0
    head: float = -2.0
    nod: float = 1.0
    ## How much of the chest's turning and bending the head goes along with, a little later. 0 is fixed on the way ahead.
    follow: float = 0.3
    ## How much later than the hips the chest turns, as a share of a round. The head is later by twice that again.
    lag: float = 0.03
    ## Degrees that each shoulder goes ahead and back with its arm. It also sinks and springs by half of it at every step.
    shrug: float = 0.0
    ## Which way hips and chest are turned all the time.
    aside: float = 0.0
    ## How high the ball of a standing foot is above the ground: more in shoes with thick soles.
    sole: float = 0.01
    ## The foot: how high it swings, toes up when landing, heel up when it leaves and right after that.
    lift: float = 0.05
    ## When it is highest, as a share of its swing. Early in a run, where the shin folds up behind.
    highest: float = 0.5
    toes: float = 16.0
    push: float = 42.0
    kick: float = 18.0
    toe_out: float = 5.0
    ## How far the heel is behind the ball: less for someone small.
    heel: float = HEEL

    def keyed(self, others, carried=None):
        """[others] are keys for the arms and whatever else goes along. [carried] are places and
        directions that go with the chest, as {"left": place, "left_aim": direction}, or keys of
        them for every frame, as from pendulum()."""
        twice = set(others) & set(carried or {})
        if twice:
            raise ValueError(f"Carried by the chest, and also given keys of their own: {', '.join(sorted(twice))}")
        at = np.arange(self.last) / self.last
        round_, late, later = 2 * np.pi * at, 2 * np.pi * (at - self.lag), 2 * np.pi * (at - 3 * self.lag)
        down = np.cos(2 * (round_ - 2 * np.pi * self.lowest))
        nod = np.cos(2 * (round_ - 2 * np.pi * (self.lowest + 0.05)))
        keys = {
            "hips": self._listed(-self.sway * np.sin(round_), self.height - self.bounce * down, self.forward + 0 * at),
            "pelvis": self._listed(self.hips_lean + 0 * at, self.aside - self.twist * np.cos(round_), -self.drop * np.sin(round_)),
            "chest": self._chest(self.lean - self.nod * nod, self.turn * np.cos(late), self.bend * np.sin(late)),
            "head": self._listed(self.head + 0.6 * self.nod * np.cos(2 * (later - 2 * np.pi * self.lowest)), self.follow * self.turn * np.cos(later), self.follow * self.bend * np.sin(later)),
        }
        if self.shrug:
            sinks = -0.5 * self.shrug * np.cos(2 * (round_ - 2 * np.pi * (self.lowest + self.lag + 0.04)))
            for side, sign in (("r", 1), ("l", -1)):
                keys[f"shrug_{side}"] = self._listed(sinks, sign * self.shrug * np.cos(late))
        for name, value in (carried or {}).items():
            keys[name] = self._with_chest(name, value, keys)
        for side, sign, ahead in (("l", -1, 0.0), ("r", 1, 0.5)):
            ball, sole = zip(*(self._foot((share + ahead) % 1.0, sign) for share in at))
            keys[f"ball_{side}"], keys[f"sole_{side}"] = list(enumerate(ball)), list(enumerate(sole))
        return Keyed(self.last, keys=keys | others, loop=True, stride=self.stride, main=list(range(0, self.last + 1, 4)))

    def _chest(self, leans, turns, bends):
        """The chest turns around the spine, however far that leans. Around an upright line the head would swing out."""
        aside = turned((0.0, self.aside, 0.0))
        return [(frame, turned_by(aside @ turned((lean, 0.0, 0.0)) @ turned((0.0, turn, bend)))) for frame, (lean, turn, bend) in enumerate(zip(leans, turns, bends))]

    def _with_chest(self, name, value, keys):
        """A direction turns with the chest, from how that is on average. A place also goes where the hips go."""
        moves_too, result = not name.endswith(("aim", "flat")), []
        each = dict(value) if isinstance(value, list) else dict.fromkeys(range(self.last), value)
        middle = turned((self.lean, self.aside, 0.0)).transposed()
        hips_middle = Vector((0.0, self.height, self.forward))
        for (frame, chest), (_frame, hips) in zip(keys["chest"], keys["hips"]):
            further = turned(chest) @ middle
            at = Vector(each[frame])
            result.append((frame, tuple(further @ (at - hips_middle) + Vector(hips) if moves_too else further @ at)))
        return result

    def _listed(self, *parts):
        return [(frame, tuple(float(part[frame]) for part in parts)) for frame in range(self.last)]

    def _foot(self, share, sign):
        """Place of the ball and turn of the sole at a share of a round after it landed."""
        out = -sign * self.toe_out
        if share < self.stance:
            landing = self.toes * max(1 - share / 0.09, 0.0)
            leaving = self.push * eased((share / self.stance - 0.52) / 0.48)
            height = self.sole + self.heel * np.sin(np.radians(landing))
            return (sign * self.width, height, self.stride * share - self.reach), (landing - leaving, out, 0.0)
        swing = (share - self.stance) / (1 - self.stance)
        behind = self.stride * self.stance - self.reach
        along = self.stride * (1 - self.stance) # as fast as the ground is
        z = between(behind, -self.reach, along * PULL, along, swing)
        height = self.sole + self.lift * np.sin(np.pi * swing ** (np.log(0.5) / np.log(self.highest))) + self.heel * np.sin(np.radians(self.toes)) * eased((swing - 0.5) / 0.5)
        pitch = -self.push - self.kick * np.sin(np.pi * min(swing / 0.55, 1.0)) + (self.push + self.toes) * eased((swing - 0.08) / 0.85)
        return (sign * self.width, float(height), float(z)), (float(pitch), out, 0.0)


def eased(share):
    share = min(max(share, 0.0), 1.0)
    return share * share * (3 - 2 * share)


def between(start, end, from_speed, to_speed, t):
    """A curve that begins and ends with these speeds."""
    return ((2 * t**3 - 3 * t * t + 1) * start + (t**3 - 2 * t * t + t) * from_speed
            + (3 * t * t - 2 * t**3) * end + (t**3 - t * t) * to_speed)
