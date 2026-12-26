"""Makes the example character in an empty project, the way SKILL.md says. Takes about a minute, and
is skipped where there is no Blender."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SKILL), str(SKILL / "scripts")]
sys.dont_write_bytecode = True

import scaffold
from kit.output import glb, joints

BLENDER = os.environ.get("BLENDER_BIN") or shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender is needed")
class Example(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = pathlib.Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        cls.tools = cls.root / "tools" / "figures"
        scaffold.install(cls.tools)
        cls.figure("new", "hero")
        cls.figure("start", "hero", "--moves", str(cls.tools / "moves" / "sword.json"))
        cls.figure("pose", "hero")

    @classmethod
    def figure(cls, *arguments, works=True):
        done = subprocess.run([sys.executable, str(cls.tools / "figure.py"), *arguments], capture_output=True, text=True)
        if works and done.returncode:
            raise AssertionError(f"{' '.join(arguments)}\n{done.stdout}{done.stderr}")
        return done.stdout + done.stderr

    def inside(self, script, empty=False):
        """Runs a test script inside Blender, with the character open or an empty file."""
        opened = ["--factory-startup"] if empty else [str(self.root / "art/figures/hero.blend")]
        call = [BLENDER, "-b", *opened, "--python-exit-code", "1", "-P", str(SKILL / "tests" / script), "--", str(self.tools)]
        done = subprocess.run(call, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout[-3000:] + done.stderr[-3000:])

    def test_moves_mean_the_same_in_every_form(self):
        self.inside("inside_moves.py")

    def test_the_body_is_one_skin_that_bends_well(self):
        self.inside("inside_body.py")

    def test_combed_hair_is_one_calm_surface(self):
        self.inside("inside_hair.py", empty=True)

    def test_turns_go_around_the_body(self):
        self.inside("inside_turning.py")

    def test_paws_follow_their_controls(self):
        self.inside("inside_beast.py", empty=True)

    def test_starting_again_does_not_overwrite(self):
        self.assertIn("exists and is the source", self.figure("start", "hero", works=False))

    def test_a_new_body_keeps_the_moves(self):
        self.assertIn("8 moves kept", self.figure("remodel", "hero"))

    def test_the_game_gets_everything(self):
        self.figure("export", "hero")
        content, _rest = glb.read(self.root / "assets/figures/hero.glb")
        names = {node["name"] for node in content["nodes"]}
        self.assertLessEqual({"hips", "item_r", "skirt_0_0"}, names)
        self.assertFalse([name for name in names if name.startswith(("ctl_", "help_"))])
        self.assertEqual(sorted(each["name"] for each in content["animations"]), ["climb", "defeat", "dodge", "fall", "ready", "run", "slash", "walk"])
        about = next(node["extras"]["moves"] for node in content["nodes"] if "extras" in node)
        self.assertAlmostEqual(about["slash"]["blows"][0], 17 / 60)
        self.assertTrue(about["run"]["loop"] and about["run"]["stride"] > 1)
        self.assertIn("face", {material["name"] for material in content["materials"]})

    def test_a_project_can_rename_joints(self):
        settings = self.tools / "settings.py"
        was = settings.read_text()
        self.addCleanup(settings.write_text, was)
        settings.write_text(was.replace("from kit.project", "from kit.output.joints import HUMANOID\nfrom kit.project").replace('front="+Z"', 'front="+Z", joints=HUMANOID'))
        self.figure("export", "hero", "--to", str(self.root / "other.glb"))
        content, _rest = glb.read(self.root / "other.glb")
        self.assertLessEqual(set(joints.HUMANOID.values()), {node["name"] for node in content["nodes"]})

    def test_moves_travel_between_figures(self):
        shutil.copyfile(self.tools / "characters" / "hero.py", self.tools / "characters" / "giant.py")
        script = self.tools / "characters" / "giant.py"
        script.write_text(script.read_text().replace("size=0.97", "size=1.5"))
        self.figure("start", "giant")
        self.assertIn("slash: 50 frames, blows at [17]", self.figure("borrow", "giant", "hero", "ready", "slash"))
        self.assertIn("ready: clear", self.figure("touch", "giant", "ready"))

    @unittest.skipUnless(os.environ.get("DISPLAY") or shutil.which("xvfb-run"), "Pictures need a screen")
    def test_pictures(self):
        for command in (["look", "hero", "--size", "120"], ["sheet", "hero", "slash", "--count", "3", "--size", "80"], ["film", "hero", "slash", "--size", "80"]):
            path = self.figure(*command).strip().splitlines()[-1]
            self.assertGreater(os.path.getsize(path), 2000, command)


if __name__ == "__main__":
    unittest.main()
