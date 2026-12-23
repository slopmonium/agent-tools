"""The body: neck, trunk, arms, hands and legs as one mesh of four-sided faces, with loops around
every joint and fingers that grow out of the palm. Tight clothes are the same mesh in another stuff.
What lies under loose clothes is left out, so that it cannot come through them.

The head is a mesh of its own, because it has expressions, and the neck ends inside it. Legs end
inside the shoes."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from mathutils.kdtree import KDTree

from kit.body.skin import OPEN_FINGER, THUMB, finger, smooth
from kit.body.standard import HIP, HIP_HEIGHT, SHOULDER, UPPER_ARM, WAIST
from kit.parts import limbs, palms
from kit.shapes.form import bump
from kit.shapes.net import Net
from kit.shapes.piece import Piece

AROUND = 28 ## points around the trunk
STEP = 18.0 ## degrees between the 20 points around a limb
HOLE = (4, 10) ## the columns of the trunk that an arm grows out of
SPLIT = 5 ## points between the legs
NECK_TOP = 0.558
ARM = ("swing", "arm", "fore", "roll", "hand", "fingers", "tips", "thumb")


@dataclass(frozen=True)
class Place:
    """Where a face is. [part] is "neck", "trunk", "arm", "hand" or "leg". [along] is the height above the
    waist on the trunk and the neck, and below the first joint on limbs, see limbs.ARM. [degrees] go
    around from the front, on limbs toward the outside. [side] is "r", "l" or "" for the trunk."""
    part: str
    side: str
    degrees: float
    along: float


def body(bulk, stuff="skin", hands=("fist", "fist"), handle=0.018, ease=None, borders=None):
    """[stuff] is a name, or a function that gives one for a Place, or None for what is covered. [hands]
    are the right and the left one, "fist" around a [handle] or "open". [ease] is how far cloth stands
    off the skin, as a function of a part, degrees and places along it, all of them arrays but the part. [borders] are places along "arm" and
    "leg" that need a loop, because the stuff changes there."""
    made = stuff if callable(stuff) else lambda _place: stuff
    maker = _Maker(bulk, hands, handle, ease or (lambda _part, _degrees, along: np.zeros(np.shape(along))), borders or {})
    form, kept = maker.net.form(made)
    weights = maker.weights()
    return [Piece(form, "torso", lambda _points: {joint: share[kept] for joint, share in weights.items()}, whole=True)]


@lru_cache
def on_trunk(bulk):
    """A rule for clothes that lie close to the trunk: they bend as the skin below them does, so that it
    cannot come through."""
    maker = _Maker(bulk, ("open", "open"), 0.018, lambda _part, _degrees, along: np.zeros(np.shape(along)), {})
    skin = [i for i, part in enumerate(maker.part) if part in ("trunk", "neck")]
    tree = KDTree(len(skin))
    for number, index in enumerate(skin):
        tree.insert(maker.net.points[index] + np.array([0, WAIST, 0]), number)
    tree.balance()
    shares = {joint: share[skin] for joint, share in maker.weights().items() if share[skin].max() > 0.004}

    def weigh(points):
        near = [tree.find_n(point, 4) for point in points]
        which = np.array([[number for _at, number, _far in found] for found in near])
        close = 1 / (np.array([[far for _at, _number, far in found] for found in near]) ** 2 + 1e-6)
        close /= close.sum(1, keepdims=True)
        return {joint: (share[which] * close).sum(1) for joint, share in shares.items()}
    return weigh


class _Maker:
    def __init__(self, bulk, hands, handle, ease, borders):
        self.b, self.ease, self.hands, self.borders, self.net = bulk, ease, hands, borders, Net()
        self.part, self.along, self.side = [], [], [] # of each point
        rows = self._trunk()
        for sign, side, hand in ((1, "r", hands[0]), (-1, "l", hands[1])):
            self._arm(rows, sign, side, palms.HANDS[hand](handle))
        self._legs(rows[0])
        self.net.relax(self._near_joints(), 5)

    # Points

    def _put(self, points, part, side, along):
        ids = self.net.add(points)
        self.part += [part] * len(ids)
        self.side += [side] * len(ids)
        self.along += list(np.broadcast_to(np.asarray(along, float), len(ids)))
        return ids

    def _grow(self, loop, rings, part, side, alongs, degrees, flip):
        for ring, along in zip(rings, alongs):
            after = self._put(ring, part, side, along)
            self._bridge(loop, after, part, side, float(np.mean(along)), degrees, flip)
            loop = after
        return loop

    def _bridge(self, one, two, part, side, along, degrees, flip):
        tag = lambda i: Place(part, side, float((degrees[i] + STEP / 2) % 360), along)
        self.net.bridge(*((two, one) if flip else (one, two)), tag)

    def _loops(self, part, places):
        """Moves the nearest loops to the borders, or adds one where there is none near."""
        borders = [at for at in self.borders.get(part, ()) if places[-1] < at < places[0]]
        kept = [at for at in places if all(abs(at - border) > 0.012 for border in borders)]
        return np.array(sorted([*kept, *borders], reverse=True))

    def _mirror(self, points, sign):
        return np.asarray(points, float) * (sign, 1, 1)

    # Neck and trunk

    def _trunk(self):
        """Rows of points from the groin to the jaw."""
        surface = limbs.trunk(self.b)
        degrees = np.arange(AROUND) * 360 / AROUND
        groin = -0.145 + 0.100 * np.sin(np.radians(degrees)) ** 2
        heights = [groin + (0.050 - groin) * share for share in (0, 0.28, 0.55, 0.80, 1.0)] + [np.full(AROUND, h) for h in (0.090, 0.130, 0.170, 0.210, 0.255, 0.300, 0.332, 0.364, 0.398, 0.430, 0.446, 0.460, 0.474, 0.488, 0.503, 0.521, 0.540, NECK_TOP)]
        rows = [self._put(surface(degrees, height, self.ease("trunk", degrees, height)), "neck" if height[0] > 0.44 else "trunk", "", height) for height in heights]
        first = next(i for i, height in enumerate(heights) if height[0] == 0.300)
        self.first = first
        for number, (low, high) in enumerate(zip(rows, rows[1:])):
            for i in range(AROUND):
                mirrored = AROUND - 1 - i
                if first <= number < first + 4 and (HOLE[0] <= i < HOLE[1] or HOLE[0] <= mirrored < HOLE[1]):
                    continue # an arm begins here
                j, middle = (i + 1) % AROUND, float((heights[number][i] + heights[number + 1][i]) / 2)
                self.net.face((low[i], low[j], high[j], high[i]), Place("neck" if middle > 0.44 else "trunk", "", (i + 0.5) * 360 / AROUND, middle))
        return rows

    # Arms and hands

    def _arm(self, rows, sign, side, hand):
        column = lambda i: i if sign > 0 else (-i) % AROUND
        rows, (start, end) = rows[self.first:self.first + 5], HOLE
        # From the armpit's front corner up, over the shoulder, down behind and back below.
        loop = [rows[r][column(start)] for r in range(4)] + [rows[4][column(c)] for c in range(start, end)] + [rows[r][column(end)] for r in range(4, 0, -1)] + [rows[0][column(c)] for c in range(end, start, -1)]
        degrees = np.arange(20) * STEP - 2 * STEP
        tube, joint = limbs.arm(self.b), np.array([SHOULDER * self.b, UPPER_ARM + limbs.ELBOW - WAIST, 0.0])
        places = np.concatenate([[0.002, -0.018, -0.038, -0.058], self._loops("arm", limbs.closer(limbs.ARM, 22, -0.275, -0.080, -0.496))])
        rings = [self._mirror(tube(degrees, np.full(20, place), self.ease("arm", degrees, np.full(20, place))) + joint, sign) for place in places]
        loop = self._grow(loop, rings, "arm", side, places, degrees, sign > 0)
        palm = joint - (0, UPPER_ARM, 0)
        to_body = lambda points: self._mirror(np.asarray(points) + palm, sign)
        grown = [self._put(to_body(ring), "hand", side, -0.5) for ring in hand.palm(degrees)]
        tag = Place("hand", side, 0.0, -0.55)
        hole = {(ring, (step + 2) % 20) for ring in (0, 1) for step in (18, 19)} # where the thumb begins
        for number, (one, two) in enumerate(zip([loop] + grown, grown)):
            for i in range(20):
                if (number - 1, i) in hole:
                    continue
                j = (i + 1) % 20
                corners = (one[i], one[j], two[j], two[i])
                self.net.face(corners[::-1] if sign > 0 else corners, tag)
        at = lambda ring, step: grown[ring][(step + 2) % 20]
        root = [at(0, 18), at(0, 19), at(0, 0), at(1, 0), at(2, 0), at(2, 19), at(2, 18), at(1, 18)]
        self._digit(root, [to_body(ring) for ring in hand.thumb()], side, "thumb", sign > 0, tag)
        webs = self._put(to_body(hand.webs()), "hand", side, -0.5)
        middles = [at(-1, 0), *webs, at(-1, 10)]
        for number in range(4):
            back, front = [at(-1, 1 + number * 2 + k) for k in range(3)], [at(-1, 19 - number * 2 - k) for k in range(3)]
            root = [*back, middles[number + 1], *front[::-1], middles[number]]
            self._digit(root, [to_body(ring) for ring in hand.finger(number)], side, "finger", sign > 0, tag)

    def _digit(self, loop, rings, side, part, flip, tag):
        by = self.net.turned(loop, rings[0])
        for ring in rings:
            after = self._put(np.roll(ring, -by, 0), part, side, -0.5)
            self.net.bridge(*((after, loop) if flip else (loop, after)), lambda _i: tag)
            loop = after
        self.net.cap(loop[::-1] if flip else loop, tag)

    # Legs

    def _legs(self, groin):
        front, back = (np.array(self.net.points[groin[i]]) for i in (0, AROUND // 2))
        share = np.linspace(0, 1, SPLIT + 2)[1:-1]
        under = self._put(np.stack([np.zeros(SPLIT), front[1] - 0.012 * np.sin(np.pi * share), front[2] + (back[2] - front[2]) * share], axis=-1), "trunk", "", -0.15)
        tube, joint = limbs.leg(self.b), np.array([HIP * self.b, HIP_HEIGHT - 0.02 - WAIST, 0.0])
        degrees = np.arange(20) * STEP - 2 * STEP
        inside = 0.5 - 0.5 * np.sin(np.radians(degrees))
        slanted = [outer + (inner - outer) * inside for outer, inner in ((-0.012, -0.100), (-0.055, -0.128), (-0.102, -0.160), (-0.152, -0.192))]
        places = slanted + [np.full(20, place) for place in self._loops("leg", limbs.closer(limbs.LEG, 25, -0.455, -0.225, -0.845))]
        for sign, side in ((1, "r"), (-1, "l")):
            loop = [groin[(i * sign) % AROUND] for i in range(AROUND // 2 + 1)] + under[::-1]
            rings = [self._mirror(tube(degrees, place, self.ease("leg", degrees, place)) + joint, sign) for place in places]
            self._grow(loop, rings, "leg", side, places, degrees, sign > 0)

    # How it bends

    def _near_joints(self):
        """Where limbs begin, which is evened out."""
        part, along, at = np.array(self.part), np.array(self.along), np.array(self.net.points)
        shoulder = np.exp(-((np.abs(at[:, 0]) - 0.125 * self.b) / 0.034) ** 2 - ((at[:, 1] - 0.375) / 0.075) ** 2) * np.isin(part, ("trunk", "arm"))
        hip = np.exp(-((at[:, 1] + 0.105) / 0.055) ** 2) * np.isin(part, ("trunk", "leg"))
        knuckles = 0.45 * np.isin(part, ("hand",))
        return np.clip(np.maximum(np.maximum(shoulder * 0.75, hip * 0.70), knuckles), 0, 0.8)

    def weights(self):
        """Each part follows its own joints, and where they meet that is spread along the surface."""
        part, side, along = np.array(self.part), np.array(self.side), np.array(self.along)
        at = np.array(self.net.points) + (0, WAIST, 0)
        shares = {}

        def give(chosen, rule, mirrored=False):
            points = at[chosen] * ((-1, 1, 1) if mirrored else (1, 1, 1))
            for joint, share in rule(points).items():
                name = joint[:-1] + "l" if mirrored and joint.endswith("_r") else joint
                shares.setdefault(name, np.zeros(len(at)))[chosen] += share
        give(np.isin(part, ("trunk", "neck")), limbs.along_trunk(self.b))
        arm = limbs.along_arm(self.b)
        rules = {"arm": arm, "leg": limbs.along_leg(self.b), "hand": arm, "thumb": THUMB}
        for number, name in enumerate(("r", "l")):
            for title, rule in rules.items():
                give((part == title) & (side == name), rule, name == "l")
            give((part == "finger") & (side == name), self._finger_rule(number), name == "l")
        joints = list(shares)
        table = np.stack([shares[joint] for joint in joints], axis=1)
        # A shoulder or a hip bends over a hand's breadth, a knuckle only over its loops.
        wide = np.isin(part, ("neck", "trunk", "arm")) * bump(at[:, 1], WAIST + 0.385, 0.125) * smooth(0.020, 0.075, np.abs(at[:, 0])) + np.isin(part, ("trunk", "leg")) * bump(at[:, 1], WAIST - 0.10, 0.09)
        table = self.net.spread(table, np.clip(wide * 1.3, 0, 0.75), 16)
        table = self.net.spread(table, 0.5 * np.isin(part, ("hand", "finger", "thumb")), 3)
        table /= table.sum(1, keepdims=True)
        for name in "lr":
            self._through_the_middle(table, joints, name)
        table[table <= np.sort(table, axis=1)[:, -5:-4]] = 0 # engines take four joints for a point, and of two equal ones both go
        table /= table.sum(1, keepdims=True)
        return {joint: table[:, i] for i, joint in enumerate(joints)}

    def _through_the_middle(self, table, joints, side):
        """Leads the bend of a shoulder over the joint that turns half as far, see limbs.by_halves."""
        middle = joints.index(f"pauldron_{side}")
        arm = np.array([joint.endswith(f"_{side}") and joint.split("_")[0] in ARM for joint in joints])
        table[:, arm] += table[:, middle:middle + 1] * limbs.HALFWAY * table[:, arm] / np.maximum(table[:, arm].sum(1, keepdims=True), 1e-9)
        table[:, middle] = 0
        table /= table.sum(1, keepdims=True)
        share = table[:, arm].sum(1)
        resting, half, whole = limbs.by_halves(share)
        table[:, arm] *= (whole / np.maximum(share, 1e-9))[:, None]
        table[:, ~arm] *= (resting / np.maximum(1 - share, 1e-9))[:, None]
        table[:, middle] = half

    def _finger_rule(self, number):
        return finger(SHOULDER * self.b) if self.hands[number] == "fist" else OPEN_FINGER
