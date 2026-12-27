"""Run by test_blender.py inside Blender, with the example character open."""
import sys
import unittest

sys.path.insert(0, sys.argv[-1])

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from kit.body.body import Body
from kit.moves import carry, ends, fidgets, fit, ground, neutral, poses, reach, read, roll, steady, strapped, strides, untangle, wobble
from kit.moves.gait import Gait
from kit.moves.hanging import swinging
from kit.moves.pendulum import pendulum
from kit.moves.sheet import Sheet, at_rest, placed
from kit.rig import record
from kit.rig.anatomy import ITEM

OTHER = Body(bulk=1.1, size=1.2, thigh=1.1, upper_arm=0.9, head=0.9)


def places_differ(one, two):
    """Metres and degrees at worst between two frames, by what is measured in both."""
    metres = degrees = 0.0
    for name in neutral.PLACES:
        a, b = neutral.placed(one[name]), neutral.placed(two[name])
        metres = max(metres, (a.translation - b.translation).length)
        if not name.startswith(("elbow", "knee")):
            degrees = max(degrees, np.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle) % 360)
    return metres, min(degrees, 360 - degrees)


class BallAndStick:
    """Stands in for solids.Solids, which takes long to build: a ball for the chest and a line for the weapon."""
    RADIUS = 0.12

    def __init__(self):
        ways = np.random.default_rng(1).normal(size=(60, 3))
        self.points = {ITEM: np.linspace((0.0, 0.1, 0.0), (0.0, 0.8, 0.0), 40), "torso": ways / np.linalg.norm(ways, axis=1)[:, None] * self.RADIUS}
        self.bones = list(self.points)

    def distance(self, part, points):
        far = np.linalg.norm(points, axis=1) - self.RADIUS if part == "torso" else np.ones(len(points))
        return np.arange(len(points)), far


class Moves(unittest.TestCase):
    def setUp(self):
        self.rig = record.rig()
        self.body = record.body(self.rig)

    def test_what_is_carried_can_be_read_back(self):
        given = read.move(self.rig, bpy.data.actions["slash"])
        carry.carry(self.rig, {"copy": neutral.checked("copy", given)}, clear=False)
        again = read.move(self.rig, bpy.data.actions["copy"])
        self.assertEqual(again["blows"], [17])
        for number in (0, 11, 17, 30, 50):
            metres, degrees = places_differ(given["frames"][number], again["frames"][number])
            self.assertLess(metres, 0.02, number)
            self.assertLess(degrees, 4.0, number)

    def test_a_pose_in_words_gives_the_same_pose(self):
        ready = read.pose(self.rig)
        move, beyond = poses.drawn(poses.Keyed(4, {}), ready, self.body)
        self.assertFalse({part: far for part, far in beyond.items() if far[0] > 0.01})
        metres, degrees = places_differ(ready, move["frames"][2])
        self.assertLess(metres, 0.012)
        self.assertLess(degrees, 0.5)

    def test_one_arm_can_be_altered_alone(self):
        given = neutral.checked("walk", read.move(self.rig, bpy.data.actions["walk"]))
        change = poses.Altered({"hand": [(1, (0.34, 0.84, -0.05)), (17, (0.36, 0.84, 0.18))]})
        new, _beyond = poses.altered(change, given, self.body)
        self.assertAlmostEqual(new["frames"][17]["hand_r"][2], 0.18, 5)
        self.assertNotEqual(new["frames"][5]["elbow_r"], given["frames"][5]["elbow_r"])
        for name in ("hand_l", "elbow_l", "foot_l", "knee_r", "hips", "head"):
            self.assertEqual(new["frames"][5][name], given["frames"][5][name], name)
        self.assertLess(np.abs(np.array(new["frames"][0]["hand_r"][:3]) - new["frames"][-1]["hand_r"][:3]).max(), 1e-6)

    def test_a_foot_on_the_ground_moves_with_it(self):
        for gait in (Gait(1.1, reach=0.33, height=0.86), Gait(2.5, stance=0.3, reach=0.25, height=0.86, lift=0.25, highest=0.36)):
            keyed = gait.keyed({"hand": [(0, (0.3, 0.8, 0.0))]})
            move, beyond = poses.drawn(keyed, read.pose(self.rig), self.body)
            self.assertEqual(move["stride"], gait.stride)
            self.assertLess(max((far for far, _frame in beyond.values()), default=0.0), 0.08)
            for name, begin in (("ball_l", 0), ("ball_r", gait.last // 2)):
                places = [place for _frame, place in keyed.keys[name]]
                carrying = [places[(begin + step) % gait.last] for step in range(int(gait.stance * gait.last))]
                for one, two in zip(carrying, carrying[1:]):
                    self.assertAlmostEqual(two[2] - one[2], gait.stride / gait.last, 6)
                self.assertGreater(min(place[1] for place in places), 0.0)
            self.assertLess(places_differ(move["frames"][0], move["frames"][-1])[0], 1e-6)

    def test_a_gait_moves_chest_and_shoulders_after_the_hips(self):
        gait = Gait(1.4, height=0.86, twist=10, turn=10, lag=0.125, shrug=8)
        keyed = gait.keyed({}, carried={"hand": pendulum(32, (0.3, 0.8, 0.1), (0.3, 0.8, 0.0), (0.3, 0.8, -0.1))})
        turns = {name: [value[1] for _frame, value in keyed.keys[name]] for name in ("pelvis", "chest")}
        self.assertEqual((int(np.argmin(turns["pelvis"])), int(np.argmax(turns["chest"]))), (0, 4))
        self.assertEqual(int(np.argmax([value[1] for _frame, value in keyed.keys["shrug_r"]])), 4)
        self.assertEqual(len(keyed.keys["hand"]), 32)

    def test_a_shrug_moves_the_shoulder_and_can_be_read_back(self):
        ready = read.pose(self.rig)
        move, _beyond = poses.drawn(poses.Keyed(10, {"shrug_r": [(0, (12.0, -7.0))]}), ready, self.body)
        carry.carry(self.rig, {"shrugged": move}, clear=False)
        raised = read.pose(self.rig, "shrugged")
        self.assertAlmostEqual(raised["raised_r"], 12.0, 0)
        self.assertAlmostEqual(raised["ahead_r"], -7.0, 0)
        self.assertAlmostEqual(raised["raised_l"], ready["raised_l"], 0)

    def test_a_hit_arrives_fast_and_stops_dead(self):
        track = poses.track([(0, (0.0,)), (10, (1.0,), poses.HIT), (20, (1.0,))], 20)[:, 0]
        self.assertGreater(track[10] - track[9], 0.12)
        self.assertAlmostEqual(track[12], 1.0)
        self.assertLessEqual(track.max(), 1.0 + 1e-9)

    def test_other_proportions_keep_feet_on_the_floor(self):
        ready = {neutral.HOLD: 0.0} | read.pose(self.rig)
        given = {"frames": [ready], "keys": [0], "blows": [], "loop": True}
        there = fit.fit(given, self.body, OTHER)["frames"][0]
        floor, was = OTHER.places()["foot_l"][1], self.body.places()["foot_l"][1]
        self.assertAlmostEqual(there["foot_l"][1] - floor, ready["foot_l"][1] - was, 2)

    def test_to_the_same_body_and_back_nothing_changes(self):
        given = {"frames": [{neutral.HOLD: 0.0} | read.pose(self.rig)], "keys": [0], "blows": [], "loop": True}
        back = fit.fit(fit.fit(given, self.body, OTHER), OTHER, self.body)["frames"][0]
        metres, degrees = places_differ(given["frames"][0], back)
        self.assertLess(metres, 1e-5)
        self.assertLess(degrees, 1e-2)

    def test_another_frame_rate_keeps_the_blow(self):
        frames = [{name: [0.0, float(number), 0, 0, 0, 0, 1] for name in neutral.PLACES} for number in range(31)]
        fast = neutral.at_rate(neutral.checked("x", {"frames": frames, "keys": [0, 11, 30], "blows": [11]}), 30, 60)
        self.assertEqual((len(fast["frames"]), fast["blows"]), (61, [22]))
        self.assertAlmostEqual(fast["frames"][22]["hips"][1], 11.0, 5)
        self.assertAlmostEqual(fast["frames"][-1]["hips"][1], 30.0, 5)

    def test_mistakes_are_named(self):
        with self.assertRaisesRegex(ValueError, "frame 0: .*hips"):
            neutral.checked("x", {"frames": [{}]})
        with self.assertRaisesRegex(ValueError, "keys, blows"):
            neutral.checked("x", {"frames": [{name: [0] * 7 for name in neutral.PLACES}], "blows": [4]})

    def test_moves_settle_where_they_should(self):
        action, ready = bpy.data.actions["slash"].copy(), bpy.data.actions["ready"]
        sheet = Sheet(self.rig, action)
        sheet.values("ctl_hand_r", "location")[-6:] += 0.05
        sheet.write("ctl_hand_r", "location")
        self.assertGreater(ends.gap(self.rig, action, ready)[0], 0.05)
        ends.settle(self.rig, action, ready)
        metres, degrees = ends.gap(self.rig, action, ready)
        self.assertLess(metres, 0.002)
        self.assertLess(degrees, 1.0)

    def test_a_sword_that_is_turned_half_round_is_the_same(self):
        action, ready = bpy.data.actions["slash"].copy(), bpy.data.actions["ready"]
        goal = ends._goal(self.rig, Sheet(self.rig, ready), Sheet(self.rig, ready))
        turned = ends._with_weapon_turned(self.rig, goal, np.pi)
        sheet = Sheet(self.rig, action)
        for (bone, kind), value in turned.items():
            sheet.values(bone, kind)[:] = value
            sheet.write(bone, kind)
        metres, degrees = ends.gap(self.rig, action, ready)
        self.assertLess(metres, 0.002)
        self.assertLess(degrees, 1.0)
        a, b = read.pose(self.rig, "ready"), read.pose(self.rig, action.name)
        self.assertLess(np.abs(np.array(a["elbow_r"]) - b["elbow_r"]).max(), 0.002)

    def test_rolling_never_takes_the_long_way(self):
        _before, weapon, _fist, _new_fist = roll.calm(self.rig, bpy.data.actions["slash"].copy())
        self.assertLess(np.abs(np.diff(weapon)).max(), 45)

    def circling(self):
        """A loop in which the weapon draws a circle in front of the hand, so the forearm has to roll."""
        turns = [2 * np.pi * frame / 32 for frame in range(32)]
        aims = [(frame, (0.8 * np.cos(turn), 0.8 * np.sin(turn), -0.6)) for frame, turn in enumerate(turns)]
        move, _beyond = poses.drawn(poses.Keyed(32, {"hand": [(0, (0.3, 1.1, -0.35))], "aim": aims}, loop=True), read.pose(self.rig), self.body, record.weapon(self.rig))
        carry.carry(self.rig, {"circling": move}, clear=False)
        return bpy.data.actions["circling"]

    def open_by(self, action):
        """Degrees at worst between the first and the last frame of a loop, as one sees it: a sword looks the same after half a turn."""
        sheet, seen = Sheet(self.rig, action), []
        with at_rest(self.rig):
            for row in (0, len(sheet) - 1):
                sheet.show(row)
                seen.append([Matrix(place).to_quaternion() for place in placed(self.rig, ("ctl_hand_r", "hand_r", "hand_l"))])
        weapon, *fists = (np.degrees(first.rotation_difference(last).angle) for first, last in zip(*seen))
        return max(min(weapon, abs(180 - weapon), 360 - weapon), *(min(fist, 360 - fist) for fist in fists))

    def test_a_fist_ends_a_loop_as_it_began(self):
        self.assertLess(self.open_by(self.circling()), 1.0)

    def test_rolling_keeps_a_loop_closed(self):
        action = self.circling()
        roll.calm(self.rig, action)
        self.assertLess(self.open_by(action), 1.0)

    def test_a_free_arm_slows_down_where_it_turns_around(self):
        places = np.array([place for _frame, place in pendulum(32, (-0.2, 0.9, 0.2), (-0.2, 0.8, 0.0), (-0.2, 0.9, -0.2), late=0)])
        self.assertTrue(np.allclose(places[[0, 8, 16]], [(-0.2, 0.9, 0.2), (-0.2, 0.8, 0.0), (-0.2, 0.9, -0.2)]))
        ways = np.diff(np.vstack([places, places[:2]]), axis=0)
        self.assertLess(np.linalg.norm(np.diff(ways, axis=0), axis=1).max(), 0.3 * np.linalg.norm(ways, axis=1).max())

    def test_a_hanging_arm_swings_from_the_shoulder_and_gives_way_later(self):
        keys = swinging(32, ahead=(-28, 20), bend=(8, 50), out=11, wrist=14)
        shoulder, _out, elbow, wrist = (np.array([value[part] for _frame, value in keys]) for part in range(4))
        self.assertLess(int(np.argmax(shoulder)), int(np.argmax(elbow)))
        self.assertLess(int(np.argmax(elbow)), int(np.argmax(wrist)))
        move, beyond = poses.drawn(poses.Keyed(32, {"hang_l": keys}, loop=True), read.pose(self.rig), self.body)
        self.assertLess(beyond.get("hand_l", (0.0, 0))[0], 0.005) # a warning comes that much before it is straight
        at, bent = self.body.places(), []
        for frame in move["frames"][:-1]: # the last one is the first again
            root = neutral.placed(frame["chest"]) @ (Vector(at["arm_l"]) - Vector(at["torso"]))
            middle, hand = Vector(frame["elbow_l"][:3]), Vector(frame["hand_l"][:3])
            bent.append(np.degrees((middle - root).angle(hand - middle)))
        self.assertTrue(np.allclose(bent, elbow, atol=1.0), np.abs(np.array(bent) - elbow).max())

    def test_a_whole_body_can_be_away(self):
        ready, way = read.pose(self.rig), (0.0, 0.0, 2.5)
        here, away = (poses.drawn(poses.Keyed(4, keys), ready, self.body)[0]["frames"][2] for keys in ({}, {"away": [(0, way)]}))
        for name in neutral.PLACES[1:]:
            self.assertTrue(np.allclose(np.subtract(away[name][:3], here[name][:3]), way, atol=1e-4), name)

    def test_a_hand_on_the_weapon_has_a_reach_too(self):
        weapon, ready = record.weapon(self.rig), read.pose(self.rig)
        far = {"hold": [(0, 1)], "hand": [(0, (0.75, 1.0, -0.2))]}
        _move, beyond = poses.drawn(poses.Keyed(4, far), ready, self.body, weapon)
        self.assertGreater(beyond["hand_l"][0], 0.05)

    def test_the_left_elbow_goes_with_the_hand_on_the_weapon(self):
        weapon, ready = record.weapon(self.rig), read.pose(self.rig)
        keys = {"hold": [(0, 1)], "hand": [(0, (0.05, 1.05, -0.30))], "aim": [(0, (0.0, 0.6, -0.8))], "elbow_l": [(0, (-1.0, 0.0, 0.0))]}
        elbows = []
        for left in ((-0.3, 0.8, 0.0), (0.3, 1.4, -0.3)): # where the hand would be without the weapon
            move, _beyond = poses.drawn(poses.Keyed(4, keys | {"left": [(0, left)]}), ready, self.body, weapon)
            carry.carry(self.rig, {"held": move}, clear=False)
            elbows.append(read.pose(self.rig, "held")["elbow_l"][:3])
        self.assertLess(np.abs(np.subtract(*elbows)).max(), 0.01)

    def shielded(self):
        """A move with a shield on the left arm, which goes from the side to the front."""
        keys = {"left": [(0, (-0.30, 1.00, -0.25)), (10, (0.05, 1.05, -0.45))], "left_aim": [(0, (0.0, 1.0, 0.0))], "elbow_l": [(0, (-0.8, -0.2, 0.4))]}
        move, _beyond = poses.drawn(poses.Keyed(10, keys, blows=[8], left_blows=True), read.pose(self.rig), self.body, strapped=True)
        carry.carry(self.rig, {"shielded": move}, clear=False)
        return bpy.data.actions["shielded"]

    def test_a_shield_stands_upright_when_it_is_asked_to(self):
        for frame in read.move(self.rig, self.shielded())["frames"]:
            fist = neutral.placed(frame["hand_l"]).to_3x3()
            self.assertGreater(-fist.col[2].y, 0.97) # its top

    def test_a_shield_lies_along_the_forearm(self):
        action = self.shielded()
        sheet = Sheet(self.rig, action)
        sheet.values("ctl_elbow_l", "location")[:] += (0.0, 0.0, 0.25)
        sheet.write("ctl_elbow_l", "location")
        self.assertGreater(strapped.follow(self.rig, action), 5.0)
        self.assertLess(strapped.follow(self.rig, action), 1.0)

    def test_blows_can_land_with_the_left_hand(self):
        self.assertTrue(read.move(self.rig, self.shielded())["left_blows"])
        self.assertNotIn("left_blows", read.move(self.rig, bpy.data.actions["slash"]))

    def test_elbows_that_fidget_become_steady(self):
        action = bpy.data.actions["ready"].copy()
        sheet = Sheet(self.rig, action)
        hands = read.move(self.rig, action)["frames"]
        middle = len(sheet) // 2
        self.assertEqual(fidgets.look(self.rig, action), {})
        sheet.values("ctl_elbow_r", "location")[middle:middle + 6:2] += (0.4, 0.0, 0.2)
        sheet.write("ctl_elbow_r", "location")
        found = fidgets.look(self.rig, action)
        self.assertEqual(list(found), ["elbow_r"])
        self.assertLessEqual({middle, middle + 2, middle + 4}, set(found["elbow_r"]))
        self.assertLessEqual(set(found["elbow_r"]), set(range(middle - 3, middle + 8)))
        (before, after), _left = steady.calm(self.rig, action).values()
        self.assertLess(after, before / 5)
        self.assertEqual(fidgets.look(self.rig, action), {})
        for old, new in zip(hands, read.move(self.rig, action)["frames"]):
            self.assertLess(np.abs(np.subtract(old["hand_r"][:3], new["hand_r"][:3])).max(), 0.001)

    def _walked(self, **changes):
        """How a walk bends elbows and knees, with an arm that swings from the shoulder unless told otherwise."""
        arm = changes.pop("arm", {"hang_l": swinging(32, ahead=(-26, 16), bend=(12, 40))})
        shape = {"stride": 1.3, "stance": 0.55, "reach": 0.33, "height": 0.86, "push": 56} | changes
        drawn, _beyond = poses.drawn(Gait(**shape).keyed({"hold": [(0, 0)]} | arm), read.pose(self.rig), self.body, record.weapon(self.rig))
        carry.carry(self.rig, {"walked": drawn}, clear=False)
        return strides.look(self.rig, bpy.data.actions["walked"])

    def test_a_head_goes_no_further_aside_than_the_hips(self):
        for shape in ({}, {"lean": -24, "hips_lean": -10, "turn": 10}):
            self._walked(**shape)
            self.assertEqual(wobble.told(wobble.look(self.rig, bpy.data.actions["walked"])), [], shape)
        self._walked(sway=0.026, bend=3.5, drop=5)
        self.assertEqual(len(wobble.told(wobble.look(self.rig, bpy.data.actions["walked"]))), 1)

    def test_what_is_held_against_the_chest_stays_there(self):
        gait = Gait(1.4, height=0.86, lean=-24, turn=12, bend=3, nod=3)
        keys = gait.keyed({}, carried={"hand": (0.05, 1.10, -0.25), "aim": (0.0, 0.0, -1.0)}).keys
        at = {name: [Vector(value) for _frame, value in keys[name]] for name in ("hand", "hips", "aim")}
        chests = [poses.turned(value).transposed() for _frame, value in keys["chest"]]
        held = np.array([chest @ (hand - hips) for chest, hand, hips in zip(chests, at["hand"], at["hips"])])
        looks = np.array([chest @ aim for chest, aim in zip(chests, at["aim"])])
        self.assertLess(max(np.ptp(held, axis=0).max(), np.ptp(looks, axis=0).max()), 1e-5)
        with self.assertRaises(ValueError):
            gait.keyed({"hand": [(0, (0.3, 0.8, 0.0))]}, carried={"hand": (0.05, 1.10, -0.25)})

    def test_a_chest_that_leans_turns_around_its_spine(self):
        chest = [poses.turned(value) for _frame, value in Gait(1.4, lean=-30, turn=12, bend=0, nod=0).keyed({}).keys["chest"]]
        up = np.array([turn @ Vector((0, 1, 0)) for turn in chest])
        self.assertLess(np.ptp(up, axis=0).max(), 1e-5)

    def test_a_walk_that_swings_well_has_nothing_to_tell(self):
        bends = self._walked()
        self.assertEqual(strides.told(bends), [])
        self.assertEqual(bends["elbow_l"].times, 1)
        self.assertGreater(bends["elbow_l"].most - bends["elbow_l"].least, 20)

    def test_a_leg_pulled_straight_is_found(self):
        found = strides.told(self._walked(stride=1.9, stance=0.62))
        self.assertTrue(any(line.startswith("knee_l is pulled straight") for line in found), found)

    def test_bends_are_counted_over_the_end_of_a_round(self):
        at = np.arange(32) / 32 * 2 * np.pi
        for times in (1, 2, 3):
            for late in (0.0, 1.0, 4.0):
                self.assertEqual(strides.rounds(40 + 15 * np.cos(times * at + late)), times)
        self.assertEqual(strides.rounds(40 + 3 * np.cos(at)), 0)

    def test_an_elbow_that_takes_the_long_way_is_found(self):
        action = bpy.data.actions["ready"].copy()
        self.assertEqual(steady.circling(self.rig, action), {})
        sheet = Sheet(self.rig, action)
        with at_rest(self.rig):
            arms = steady._arms(self.rig, sheet, "r")
            for row, turn in enumerate(np.linspace(0, 2 * np.pi, len(sheet))):
                steady._point(self.rig, sheet, row, "r", arms[row], turn)
        sheet.write("ctl_elbow_r", "location")
        found = steady.circling(self.rig, action)
        self.assertEqual(list(found), ["r"])
        first, last = found["r"]
        self.assertGreater(last - first, len(sheet) * 0.7)

    def test_a_planted_weapon_is_known_everywhere(self):
        ready = read.pose(self.rig)
        move, _beyond = poses.drawn(poses.Keyed(20, {}, planted=[(5, 9)]), ready, self.body)
        carry.carry(self.rig, {"planted": move}, clear=False)
        action = bpy.data.actions["planted"]
        self.assertEqual(Sheet(self.rig, action).planted, [5, 6, 7, 8, 9])
        given = neutral.checked("planted", read.move(self.rig, action))
        self.assertEqual(neutral.at_rate(given, 30, 60)["planted"], [[10, 18]])
        self.assertEqual(fit.fit(given, self.body, OTHER)["planted"], [[5, 9]])

    def test_a_still_loop_can_lean_on_its_weapon(self):
        move, _beyond = poses.drawn(poses.Keyed(20, {}, loop=True, planted=[(0, 20)]), read.pose(self.rig), self.body)
        carry.carry(self.rig, {"leaning": move}, clear=False)
        given = neutral.checked("leaning", read.move(self.rig, bpy.data.actions["leaning"]))
        self.assertEqual((len(given["frames"]), given["planted"]), (1, [[0, 0]]))

    def planted(self, keys, clear=False):
        """A move whose weapon is planted in frames 8 to 10."""
        move, _beyond = poses.drawn(poses.Keyed(16, keys, blows=[8], planted=[(8, 10)]), read.pose(self.rig), self.body, record.weapon(self.rig))
        carry.carry(self.rig, {"planted": move}, clear=clear)
        return bpy.data.actions["planted"]

    def test_only_a_planted_weapon_is_measured(self):
        action, model = self.planted({}), record.model(self.rig)
        before, _frame = ground.gap(self.rig, model, action)
        sheet = Sheet(self.rig, action)
        sheet.values("ctl_hand_r", "location")[[9, 12]] += (0.0, 0.0, 0.05) # 12 does not count
        sheet.write("ctl_hand_r", "location")
        after, frame = ground.gap(self.rig, model, action)
        self.assertAlmostEqual(after - before, 0.05, 2)
        self.assertEqual(frame, 9)
        self.assertIsNone(ground.gap(self.rig, model, bpy.data.actions["slash"]))

    def test_cleaning_leaves_a_planted_weapon_where_it_is(self):
        out_of_reach = {"hand": [(0, poses.REST), (8, (0.75, 1.0, -0.4)), (10, (0.75, 1.0, -0.4)), (16, poses.REST)], "flat": [(0, poses.REST), (8, (1.0, 0.3, 0.0)), (10, (1.0, 0.3, 0.0)), (16, poses.REST)]}
        action = self.planted(out_of_reach)
        places, turns = (Sheet(self.rig, action).values("ctl_hand_r", kind)[8:11].copy() for kind in ("location", "rotation_quaternion"))
        self.assertGreater(reach.ease(self.rig, action)["r"][0], 0.05)
        roll.calm(self.rig, action)
        sheet = Sheet(self.rig, action)
        self.assertLess(np.abs(sheet.values("ctl_hand_r", "location")[8:11] - places).max(), 0.002)
        for old, new in zip(turns, sheet.values("ctl_hand_r", "rotation_quaternion")[8:11]):
            degrees = np.degrees(Quaternion(old).rotation_difference(Quaternion(new)).angle)
            self.assertLess(min(degrees, 360 - degrees, abs(180 - degrees)), 2.0) # a sword looks the same after half a turn

    def test_giving_a_move_leaves_a_planted_weapon_where_it_is(self):
        in_the_chest = {"hand": [(0, (0.05, 1.0, -0.1))], "aim": [(0, (0.0, 0.2, 1.0))]}
        places = [Sheet(self.rig, self.planted(in_the_chest, clear)).values("ctl_hand_r", "location")[8:11] for clear in (False, True)]
        self.assertLess(np.abs(np.subtract(*places)).max(), 0.001)

    def test_untangling_leaves_a_planted_weapon_where_it_is(self):
        through_the_body = {"hand": [(0, poses.REST), (4, (0.05, 1.0, -0.1)), (12, (0.05, 1.0, -0.1))], "aim": [(0, poses.REST), (4, (0.0, 0.2, 1.0)), (12, (0.0, 0.2, 1.0))]}
        move, _beyond = poses.drawn(poses.Keyed(12, through_the_body, planted=[(8, 10)]), read.pose(self.rig), self.body, record.weapon(self.rig))
        carry.carry(self.rig, {"planted": move}, clear=False)
        action = bpy.data.actions["planted"]
        before = Sheet(self.rig, action).values("ctl_hand_r", "location").copy()
        untangle.Untangler(self.rig, BallAndStick(), action).run(lambda _told: None)
        moved = np.abs(Sheet(self.rig, action).values("ctl_hand_r", "location") - before).max(axis=1)
        self.assertLess(moved[8:11].max(), 0.002)
        self.assertGreater(moved.max(), 0.01)

    def test_an_arm_never_snaps_straight(self):
        action = bpy.data.actions["ready"].copy()
        sheet = Sheet(self.rig, action)
        middle, count = len(sheet) // 2, len(sheet)
        way = np.interp(range(count), (0, middle, count - 1), (0.0, 0.5, 0.0))
        sheet.values("ctl_hand_r", "location")[:] += way[:, None] * (1.0, 0.0, 0.0)
        sheet.write("ctl_hand_r", "location")
        before, after = reach.ease(self.rig, action)["r"]
        self.assertGreater(before, 0.05)
        self.assertEqual(after, 0.0)

    def test_a_hand_within_reach_is_left_alone(self):
        action = bpy.data.actions["ready"].copy()
        before = read.move(self.rig, action)["frames"]
        reach.ease(self.rig, action)
        self.assertEqual(before, read.move(self.rig, action)["frames"])
        shares = [reach.soft(share) for share in np.linspace(0.8, 1.5, 50)]
        self.assertGreater(np.diff(shares).min(), 0.0)
        self.assertLess(max(shares), 1.0)


result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(Moves))
sys.exit(not result.wasSuccessful())
