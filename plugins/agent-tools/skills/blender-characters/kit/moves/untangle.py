"""Moves arms and weapon apart where a move leads them through each other or the body.

It looks for the smallest and smoothest change of the controls after which the real surfaces are
clear, so that a move keeps its look. Where small steps lead nowhere, because a blade has to go
around something, it tries detours. Cloth and hair do not count, they swing by themselves in
a game. A weapon that is planted on the ground stays there, and only the arms make way. Check the
result with touch.py."""
import numpy as np
from mathutils import Quaternion, Vector

from kit.moves.sheet import Sheet, at_rest, placed
from kit.rig import record
from kit.rig.anatomy import ITEM, LEFT_ITEM, TRUNK

## What may change: control, "move" or "turn", along or about which own axes, and what counts as one step.
KNOBS = [("ctl_hand_r", "move", (0, 1, 2), 0.02), ("ctl_hand_r", "turn", (0, 1, 2), np.radians(4)),
         ("ctl_hand_l", "move", (0, 1, 2), 0.02), ("ctl_elbow_r", "move", (0, 1, 2), 0.06), ("ctl_elbow_l", "move", (0, 1, 2), 0.06),
         ("ctl_grip_r", "turn", (0, 1, 2), np.radians(8)), ("ctl_grip_l", "turn", (0, 1, 2), np.radians(8))]
COUNT = sum(len(axes) for _bone, _kind, axes, _step in KNOBS)
OF_WEAPON = np.array([bone == "ctl_hand_r" for bone, _kind, axes, _step in KNOBS for _axis in axes])
MARGIN = 0.009 ## how far apart parts should be, in metres
NEAR = 0.025 ## points this close are watched while the controls are tried
DEEP, STAY, STAY_IN_BLOW, EVEN, STEADY = (1.0e5, 1.5e6), 0.4, 4.0, 6.0, 0.6 ## contacts count more at the end
NEVER = 1e9 ## for what must not change
ROUNDS, TRY, CLEAR = 14, 0.25, 0.0015
DETOURS, WIDTH, FAR, TRIES = 3, 5.0, 4.0, 90 ## rounds of them, their length in frames, their size in steps, and how many to try


def pairs(strapped=False):
    """Parts that must not go through each other. What is [strapped] to the left arm lies on that arm."""
    result = [(ITEM, part) for part in (*TRUNK, "arm_l", "arm_r", "fore_l", "fore_r", "pauldron_l", "pauldron_r", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r")]
    if strapped:
        result += [(LEFT_ITEM, part) for part in (ITEM, *TRUNK, "arm_r", "fore_r", "hand_r", "pauldron_r", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r")]
    for own, other in (("l", "r"), ("r", "l")):
        for part in (f"fore_{own}", f"hand_{own}"):
            result += [(part, thing) for thing in (*TRUNK, f"arm_{other}", f"pauldron_{other}")]
    return result + [("fore_l", "fore_r"), ("hand_l", "fore_r"), ("hand_r", "fore_l")]


class Untangler:
    def __init__(self, rig, parts, action):
        self.rig, self.solids, self.sheet = rig, parts, Sheet(rig, action)
        self.changes = np.zeros((len(self.sheet), COUNT))
        kinds = {(bone, "location" if kind == "move" else "rotation_quaternion") for bone, kind, *_rest in KNOBS}
        self.old = {key: self.sheet.values(*key).copy() for key in kinds}
        self.pairs = [pair for a, b in pairs(record.strapped(rig)) if a in parts.bones and b in parts.bones for pair in ((a, b), (b, a))]
        self.parts = list(parts.bones)
        self.balls = {part: (points.mean(axis=0), np.linalg.norm(points - points.mean(axis=0), axis=1).max()) for part, points in parts.points.items()}
        self.firm = None

    def run(self, log):
        with at_rest(self.rig):
            watched = self._all(self.changes)
            before = [self._depth(each) for each in watched]
            self.firm = self._firm(before)
            for deep in DEEP:
                watched = self._descend(watched, deep)
            for _detour in range(DETOURS):
                if max(map(self._depth, watched)) < CLEAR:
                    break
                watched = self._detour(watched, DEEP[-1])
                watched = self._descend(self._descend(watched, DEEP[0]), DEEP[-1])
            self._put(self.changes)
        after = [self._depth(each) for each in watched]
        log(f"{self.sheet.action.name}: went {max(before) * 1000:.0f} mm deep in {sum(depth > 0.002 for depth in before)} frames, now {max(after) * 1000:.0f} mm in {sum(depth > 0.002 for depth in after)}. " + self._told())
        if self.changes.any():
            for bone, kind in self.old:
                self.sheet.write(bone, kind)

    def _all(self, changes):
        return [self._contacts(row, change) for row, change in enumerate(changes)]

    def _descend(self, watched, deep):
        """Goes downhill from the present changes, in ever smaller steps where a step fails."""
        damping, best = 1.0, self._cost(watched, self.changes, deep)
        for _round in range(ROUNDS):
            busy = [row for row, each in enumerate(watched) if len(each[1]) and each[1].max() > 0]
            if not busy or damping > 1e4:
                break
            changes = self.changes + self._step(watched, busy, deep, damping)
            tried = self._all(changes)
            cost = self._cost(tried, changes, deep)
            if cost < best:
                gain, best = (best - cost) / best, cost
                self.changes, watched, damping = changes, tried, max(damping / 4, 1e-3)
                if gain < 0.01:
                    break
            else:
                damping *= 8
        return watched

    def _detour(self, watched, deep):
        """Tries larger changes around the worst frame and keeps the best."""
        worst = int(np.argmax([self._depth(each) for each in watched]))
        rows = np.arange(len(watched))
        bump = np.exp(-(((rows - worst) / WIDTH) ** 2) / 2) * (np.abs(rows - worst) < 3 * WIDTH)
        may = bump[:, None] * (self.firm < NEVER)
        near = rows[(bump > 0.25)]
        chance = np.random.default_rng(worst)
        best = None
        for _try in range(TRIES):
            changes = self.changes + may * chance.normal(size=COUNT) * FAR * chance.uniform(0.3, 1.3)
            tried = {row: self._contacts(row, changes[row]) for row in near}
            cost = self._cost(tried.values(), changes, deep)
            if best is None or cost < best[0]:
                best = cost, changes
        self.changes = best[1]
        return self._all(self.changes)

    def _told(self):
        most, at = [], 0
        for bone, kind, axes, step in KNOBS:
            size = np.linalg.norm(self.changes[:, at:at + len(axes)], axis=1).max() * step
            most.append(f"{bone[4:]} {size * 100:.0f} cm" if kind == "move" else f"{bone[4:]} {np.degrees(size):.0f} deg")
            at += len(axes)
        return "Changed at most: " + ", ".join(most)

    def _firm(self, depths):
        """How much each knob wants to stay as it is, for each frame. Clear ends are where other moves go on."""
        firm = np.full((len(depths), COUNT), STAY)
        for blow in self.sheet.blows:
            firm[blow - self.sheet.first - 1:blow - self.sheet.first + 2] = STAY_IN_BLOW
        if not self.sheet.loops:
            for end in (0, -1):
                if depths[end] < 0.002:
                    firm[end] = NEVER
        for row in self.sheet.planted:
            firm[row, OF_WEAPON] = NEVER
        return firm

    def _cost(self, watched, changes, deep):
        return deep * sum((each[1] ** 2).sum() for each in watched) + (self.firm * changes**2).sum() + sum(weight * (matrix @ changes).ravel() @ (matrix @ changes).ravel() for matrix, weight in self._evenness())

    def _evenness(self):
        count = len(self.sheet)
        first = np.diff(np.eye(count), axis=0)
        second = np.diff(np.eye(count), n=2, axis=0)
        if self.sheet.loops:
            first = np.vstack([first, 10 * (np.eye(count)[0] - np.eye(count)[-1])])
        return (first, STEADY), (second, EVEN)

    def _step(self, watched, busy, deep, damping):
        count = len(self.sheet)
        matrix = sum(weight * np.kron(each.T @ each, np.eye(COUNT)) for each, weight in self._evenness())
        matrix = matrix + np.diag(self.firm.ravel() + damping * 0.05)
        wanted = -(self.firm * self.changes).ravel()
        for each, weight in self._evenness():
            wanted -= weight * (each.T @ each @ self.changes).ravel()
        for row in busy:
            slopes = self._slopes(row, watched[row])
            own = slice(row * COUNT, (row + 1) * COUNT)
            matrix[own, own] += deep * (slopes.T @ slopes + 1e-7 * damping * np.eye(COUNT))
            wanted[own] -= deep * slopes.T @ watched[row][1]
        step = np.linalg.solve(matrix, wanted).reshape(count, COUNT)
        return step * min(1.0, 1.5 / max(np.abs(step).max(), 1e-9))

    def _slopes(self, row, watched):
        """How the depth of each watched point changes with each knob."""
        result = np.empty((len(watched[1]), COUNT))
        for knob in range(COUNT):
            change = self.changes[row].copy()
            change[knob] += TRY
            result[:, knob] = (self._depths(row, change, watched) - watched[1]) / TRY
        return result

    def _contacts(self, row, change):
        """Pairs of parts, which of their points are close to each other, and how deep those are."""
        places = self._places(row, change)
        found, depths = [], []
        for a, b in self.pairs:
            seen = np.linalg.inv(places[b]) @ places[a]
            (center, radius), (other, size) = self.balls[a], self.balls[b]
            if np.linalg.norm(seen[:3, :3] @ center + seen[:3, 3] - other) > radius + size + NEAR:
                continue
            around, distance = self.solids.distance(b, self.solids.points[a] @ seen[:3, :3].T + seen[:3, 3])
            near = distance < NEAR
            if near.any():
                found.append((a, b, around[near]))
                depths.append(np.clip(MARGIN - distance[near], 0, None))
        return found, np.concatenate(depths) if depths else np.zeros(0)

    def _depths(self, row, change, watched):
        places = self._places(row, change)
        result = []
        for a, b, near in watched[0]:
            seen = np.linalg.inv(places[b]) @ places[a]
            depth = np.zeros(len(near))
            around, distance = self.solids.distance(b, self.solids.points[a][near] @ seen[:3, :3].T + seen[:3, 3])
            depth[around] = np.clip(MARGIN - distance, 0, None)
            result.append(depth)
        return np.concatenate(result) if result else np.zeros(0)

    @staticmethod
    def _depth(watched):
        return max(watched[1].max() - MARGIN, 0.0) if len(watched[1]) else 0.0

    def _places(self, row, change):
        self._put_row(row, change)
        self.sheet.show(row)
        return dict(zip(self.parts, placed(self.rig, self.parts)))

    def _put(self, changes):
        for row, change in enumerate(changes):
            self._put_row(row, change)

    def _put_row(self, row, change):
        for (bone, kind), old in self.old.items():
            self.sheet.values(bone, kind)[row] = old[row]
        at = 0
        for bone, kind, axes, step in KNOBS:
            amount = np.zeros(3)
            amount[list(axes)] = change[at:at + len(axes)] * step
            at += len(axes)
            if kind == "move":
                self.sheet.values(bone, "location")[row] += amount
            else:
                turns = self.sheet.values(bone, "rotation_quaternion")
                turns[row] = Quaternion(turns[row]) @ Quaternion(Vector(amount), float(np.linalg.norm(amount)))
