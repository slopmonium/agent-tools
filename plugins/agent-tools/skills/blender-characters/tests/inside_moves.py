"""Run by test_blender.py inside Blender, with the example character open."""
import sys
import unittest

sys.path.insert(0, sys.argv[-1])

import bpy
import numpy as np

from kit.body.body import Body
from kit.moves import carry, ends, fit, neutral, poses, reach, read, roll, steady
from kit.moves.gait import Gait
from kit.moves.pendulum import pendulum
from kit.moves.sheet import Sheet
from kit.rig import record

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
            self.assertLess(max(far for far, _frame in beyond.values()), 0.08)
            for name, begin in (("ball_l", 0), ("ball_r", gait.last // 2)):
                places = [place for _frame, place in keyed.keys[name]]
                carrying = [places[(begin + step) % gait.last] for step in range(int(gait.stance * gait.last))]
                for one, two in zip(carrying, carrying[1:]):
                    self.assertAlmostEqual(two[2] - one[2], gait.stride / gait.last, 6)
                self.assertGreater(min(place[1] for place in places), 0.0)
            self.assertLess(places_differ(move["frames"][0], move["frames"][-1])[0], 1e-6)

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
        with self.assertRaisesRegex(ValueError, "keys or blows"):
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

    def test_a_free_arm_slows_down_where_it_turns_around(self):
        places = np.array([place for _frame, place in pendulum(32, (-0.2, 0.9, 0.2), (-0.2, 0.8, 0.0), (-0.2, 0.9, -0.2), late=0)])
        self.assertTrue(np.allclose(places[[0, 8, 16]], [(-0.2, 0.9, 0.2), (-0.2, 0.8, 0.0), (-0.2, 0.9, -0.2)]))
        ways = np.diff(np.vstack([places, places[:2]]), axis=0)
        self.assertLess(np.linalg.norm(np.diff(ways, axis=0), axis=1).max(), 0.3 * np.linalg.norm(ways, axis=1).max())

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

    def test_elbows_that_fidget_become_steady(self):
        action = bpy.data.actions["ready"].copy()
        sheet = Sheet(self.rig, action)
        hands = read.move(self.rig, action)["frames"]
        middle = len(sheet) // 2
        sheet.values("ctl_elbow_r", "location")[middle:middle + 6:2] += (0.4, 0.0, 0.2)
        sheet.write("ctl_elbow_r", "location")
        (before, after), _left = steady.calm(self.rig, action).values()
        self.assertLess(after, before / 5)
        for old, new in zip(hands, read.move(self.rig, action)["frames"]):
            self.assertLess(np.abs(np.subtract(old["hand_r"][:3], new["hand_r"][:3])).max(), 0.001)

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
