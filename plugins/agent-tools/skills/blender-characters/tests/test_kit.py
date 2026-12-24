"""What needs no Blender: proportions, shapes, pictures, names and scaffolding."""
import contextlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SKILL = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SKILL), str(SKILL / "scripts")]
sys.dont_write_bytecode = True

import scaffold

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:
    raise unittest.SkipTest("numpy and Pillow are needed")

from kit.body import standard
from kit.body.beast import Beast
from kit.body.body import ANKLE, Body, fitted
from kit.body.build import Build
from kit.commands import table
from kit.moves import chained, paths
from kit.output import glb, joints
from kit.parts import gaze
from kit.reference import compare, drawing, measure

OTHER = Body(bulk=0.9, size=1.1, head=1.1, neck=1.2, trunk=0.9, shoulders=1.1, upper_arm=1.1, forearm=1.1, thigh=1.2, shin=1.1)


class Chained(unittest.TestCase):
    """Equations taken frame by frame give what they give as a whole."""

    def test_a_chain_and_a_loop_are_solved(self):
        chance = np.random.default_rng(3)
        for count, loops in ((8, False), (9, False), (3, False), (9, True)):
            bends = np.diff(np.eye(count), n=2, axis=0)
            if loops:
                bends = np.vstack([bends, np.eye(count)[0] - np.eye(count)[-1]])
            parts = chance.normal(size=(count, 4, 4))
            own = parts @ parts.transpose(0, 2, 1) + np.eye(4)
            even, wanted = 6 * bends.T @ bends, chance.normal(size=(count, 4))
            found = chained.solve(even, own, wanted)
            back = even @ found + np.einsum("nij,nj->ni", own, found)
            np.testing.assert_allclose(back, wanted, atol=1e-9)


class Proportions(unittest.TestCase):
    def test_the_standard_body_changes_nothing(self):
        self.assertEqual(Body(bulk=1.05).places(), {name: tuple(at) for name, at in standard.origins(1.05).items()})

    def test_the_floor_stays_the_floor(self):
        soles = OTHER.reshape(np.array([[0.09, 0.0, 0.0]]), {"foot_r": np.array([1.0])}, [])
        self.assertAlmostEqual(soles[0][1], 0.0)

    def test_limbs_have_their_lengths(self):
        at = {name: np.array(place) for name, place in OTHER.places().items()}
        upper, fore, palm = OTHER.arm
        self.assertAlmostEqual(np.linalg.norm(at["arm_l"] - at["fore_l"]), upper)
        self.assertAlmostEqual(np.linalg.norm(at["fore_l"] - at["grip_l"]), fore + palm)
        self.assertAlmostEqual(np.linalg.norm(at["leg_r"] - at["shin_r"]), OTHER.leg[0])
        self.assertAlmostEqual(np.linalg.norm(at["shin_r"] - at["foot_r"]), OTHER.leg[1])

    def test_neighbours_meet_at_their_joint(self):
        """Or skin that belongs half to each would tear."""
        elbow = np.array([standard.origins(OTHER.bulk)["fore_r"]])
        ends = [OTHER.reshape(elbow, {joint: np.array([1.0])}, []) for joint in ("arm_r", "fore_r")]
        np.testing.assert_allclose(*ends)

    def test_a_weapon_keeps_its_size(self):
        grip = np.array(standard.origins(OTHER.bulk)["grip_r"])
        ends = OTHER.reshape(np.array([grip, grip + (0, 0, -1.0)]), {"item_r": np.ones(2)}, [])
        self.assertAlmostEqual(np.linalg.norm(ends[0] - ends[1]), 1.0)

    def test_proportions_are_read_back_from_a_drawing(self):
        at, tall = OTHER.places(), 2.0
        crown = OTHER.reshape(np.array([[0, standard.CROWN, 0], [0, standard.HIP_HEIGHT + 0.52 + standard.CHIN[1], 0]]), {"head": np.ones(2)}, [])[:, 1]
        found = fitted(tall, crown[0] / tall, crown[1] / tall, at["arm_r"][1] / tall, at["leg_r"][1] / tall, at["shin_r"][1] / tall, (at["grip_r"][1] + OTHER.arm[2]) / tall, 2 * at["arm_r"][0] / tall, OTHER.bulk).places()
        for part, place in at.items():
            np.testing.assert_allclose(found[part], place, atol=0.02, err_msg=part)

    def test_ankles_are_where_the_shin_ends(self):
        self.assertAlmostEqual(standard.origins(1.0)["foot_r"][1], ANKLE)


class FourLegs(unittest.TestCase):
    def test_parents_come_first_and_sides_are_alike(self):
        joints, seen = Beast(size=1.5, bulk=1.2).skeleton([]), {""}
        for name, joint in joints.items():
            self.assertIn(joint.parent, seen, name)
            seen.add(name)
            if name.endswith("_r"):
                x, y, z = joint.at
                self.assertEqual(joints[f"{name[:-1]}l"].at, (-x, y, z))

    def test_its_own_joints_are_known(self):
        self.assertEqual(Beast().own, [])
        self.assertEqual(Beast(joints=Beast().joints | {"ear_r": ("head", (0, 1, 0), (0, 2, 0))}).own, ["ear_r", "ear_l"])

    def test_commands_for_arms_say_that_they_are(self):
        self.assertTrue(table.find("untangle").upright)
        self.assertFalse(table.find("pose").upright)


class Builds(unittest.TestCase):
    STRONG = Build(neck=1.2, chest=1.1, waist=1.1, hips=1.1, arms=1.3, forearms=1.3, thighs=1.2, calves=1.2)

    def filled(self, points, joint, build=STRONG, hung=()):
        points = np.array(points, float)
        return build.fill(points, {joint: np.ones(len(points))}, 1.0, hung) - points

    def test_the_standard_build_changes_nothing(self):
        self.assertFalse(self.filled([[0.12, 1.1, 0.02]], "torso", Build()).any())

    def test_joints_stay_where_they_are(self):
        at = standard.origins(1.0)
        for part, joint in (("arm_r", "arm_r"), ("fore_l", "fore_l"), ("shin_r", "leg_r")):
            np.testing.assert_allclose(self.filled([at[part]], joint), 0, atol=1e-9)

    def test_both_sides_are_alike(self):
        for joint, place in (("arm", (0.20, 1.30, 0.02)), ("shin", (0.13, 0.35, 0.03)), ("shoulder", (0.09, 1.25, -0.06))):
            right, left = self.filled([place], f"{joint}_r"), self.filled([(-place[0], *place[1:])], f"{joint}_l")
            np.testing.assert_allclose(right * (-1, 1, 1), left, atol=1e-9)

    def test_limbs_grow_outward_and_hands_stay(self):
        self.assertGreater(self.filled([[0.21, 1.28, 0.0]], "arm_r")[0][0], 0.01)
        self.assertFalse(self.filled([[0.17, 0.80, 0.0]], "hand_r").any())

    def test_cloth_keeps_its_distance_from_the_hips(self):
        near, far = self.filled([[0.14, 0.93, 0.0]], "hips")[0], self.filled([[0.24, 0.40, 0.0]], "skirt_0_1", hung={"skirt": "hips"})[0]
        np.testing.assert_allclose(near, far, atol=2e-3)


class Pictures(unittest.TestCase):
    def setUp(self):
        self.folder = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.folder / "drawing.png"
        image = Image.new("RGB", (300, 440), (240, 240, 235))
        pen = ImageDraw.Draw(image)
        pen.rectangle((100, 20, 199, 419), fill=(40, 80, 160))
        pen.rectangle((130, 300, 169, 419), fill=(240, 240, 235)) # between the legs
        image.save(self.path)

    def test_finds_the_figure_on_its_background(self):
        inside = drawing.figure(drawing.load(self.path))
        self.assertEqual(tuple(map(int, drawing.bounds(inside))), (100, 20, 200, 420))
        self.assertEqual(len(drawing.runs(inside, 400)), 2)

    def test_what_is_enclosed_belongs_to_the_figure(self):
        rows = np.full((40, 40, 4), 255, np.uint8)
        rows[5:35, 5:35, :3] = 0
        rows[15:25, 15:25, :3] = 255 # white cloth on white paper
        self.assertTrue(drawing.figure(rows)[20, 20])

    def test_the_ruler_reads_widths_and_colours(self):
        found = measure.ruler(self.path, self.folder / "ruler.png")
        self.assertEqual(found["tall"], 400)
        self.assertEqual(len(found["widths"][2][1]), 2)
        self.assertEqual(found["colors"][0][0], "2850a0")
        self.assertTrue((self.folder / "ruler.png").exists())

    def test_a_picture_agrees_with_itself(self):
        rows = drawing.load(self.path).copy()
        rows[..., 3] = np.where(drawing.figure(rows), 255, 0)
        _picture, agreement, differences = compare.compare(rows, rows)
        self.assertEqual(agreement, 1.0)
        self.assertTrue(all(difference == 0 for _height, difference in differences))

    def test_faces_are_drawn_on_skin(self):
        skin = (0.9, 0.7, 0.6)
        for name, look in gaze.GAZES.items():
            picture = gaze.draw(gaze.Face((0.2, 0.5, 0.8), (0.1, 0.1, 0.2), look), skin, 64)
            np.testing.assert_allclose(picture[0, 0], skin, atol=0.01, err_msg=name)
            self.assertGreater(np.ptp(picture), 0.5)


class Ways(unittest.TestCase):
    """Something is in the way only near the end of a move."""

    VALUES = np.arange(-2.0, 3.0)

    def setUp(self):
        self.cost = np.repeat(0.05 * self.VALUES[None] ** 2, 33, axis=0)
        self.cost[24:31, :3] += 100.0

    def way(self, loops):
        return paths.through(self.cost, [self.VALUES], [self.VALUES], 0.45, loops)[:, 0]

    def test_it_goes_around(self):
        for loops in (False, True):
            self.assertGreater(self.way(loops)[25:30].min(), 0.5)

    def test_a_loop_ends_where_it_begins(self):
        way = self.way(True)
        self.assertAlmostEqual(way[0], way[-1])
        self.assertLess(np.abs(np.diff(np.append(way, way[1]))).max(), 0.5)


class Files(unittest.TestCase):
    def test_names_change_and_numbers_stay(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder, "figure.glb")
            glb.write(path, {"nodes": [{"name": "hips"}, {"name": "cape_0_0"}, {}]}, b"numbers!")
            glb.rename(path, joints.HUMANOID)
            content, rest = glb.read(path)
            self.assertEqual([node["name"] for node in content["nodes"]], ["Hips", "cape_0_0", ""])
            self.assertEqual(rest, b"numbers!")

    def test_no_two_joints_get_one_name(self):
        for names in (joints.HUMANOID, joints.MIXAMO):
            self.assertEqual(joints.checked(names), names)
            self.assertLessEqual(set(names), set(standard.skeleton(1.0, [])))
        with self.assertRaises(ValueError):
            joints.checked({"arm_l": "Arm", "arm_r": "Arm"})


class Commands(unittest.TestCase):
    def test_every_command_exists(self):
        for command in table.COMMANDS:
            module, function = command.does.split(".")
            self.assertIn(f"\ndef {function}(", (SKILL / "kit" / "commands" / f"{module}.py").read_text(), command.name)

    def test_options_are_understood(self):
        options = table.parser().parse_args(["compare", "wren", "front.png", "--view", "35", "--box", "0", "0", "0.5", "1"])
        self.assertEqual((options.name, options.view, options.box), ("wren", 35.0, [0.0, 0.0, 0.5, 1.0]))


class Scaffolding(unittest.TestCase):
    def test_an_update_leaves_the_project_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            target = pathlib.Path(folder, "tools", "figures")
            scaffold.install(target)
            (target / "settings.py").write_text("ours")
            (target / "characters").mkdir()
            (target / "characters" / "one.py").write_text("ours too")
            (target / "kit" / "old.py").write_text("gone in this version")
            scaffold.install(target)
            self.assertEqual((target / "settings.py").read_text(), "ours")
            self.assertEqual((target / "characters" / "one.py").read_text(), "ours too")
            self.assertFalse((target / "kit" / "old.py").exists())

    def test_the_project_is_found_from_anywhere(self):
        for at in ("tools/figures", "figures", "a/b/c"):
            with self.subTest(at), tempfile.TemporaryDirectory() as folder:
                command = [sys.executable, SKILL / "scripts" / "scaffold.py", folder, "--at", at]
                subprocess.run(command, check=True, capture_output=True)
                asked = "from kit.project import Place; from pathlib import Path; print(Place(Path.cwd()).root)"
                told = subprocess.run([sys.executable, "-c", asked], cwd=pathlib.Path(folder, at), check=True, capture_output=True, text=True)
                self.assertEqual(told.stdout.strip(), str(pathlib.Path(folder).resolve()))

    def test_profiles_bring_their_own_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            scaffold.install(pathlib.Path(folder), "element-combat-system")
            self.assertIn("KINDS", pathlib.Path(folder, "settings.py").read_text())
            self.assertTrue(pathlib.Path(folder, "read_moves.gd").exists())


if __name__ == "__main__":
    unittest.main()
