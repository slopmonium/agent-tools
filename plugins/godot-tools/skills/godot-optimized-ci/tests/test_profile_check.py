import json
import unittest

from helpers import fake_api
from feature_rules import Pinned
from project_scan import Where
import profile_check

W = Where("a.gd", 3)


def problems(pinned, custom, disabled=()):
    gdbuild = json.dumps({"type": "build_profile", "disabled_classes": list(disabled)})
    return [m for _, m in profile_check.check(pinned, fake_api(), custom, gdbuild)]


class CheckTest(unittest.TestCase):
    def test_clean(self):
        p = Pinned(classes={"Area2D": W}, options={"disable_physics_2d": W}, modules={"regex": W})
        self.assertEqual(problems(p, 'modules_enabled_by_default = "no"\nmodule_regex_enabled = "yes"\n'), [])

    def test_option_removes_a_pinned_class_or_its_parent(self):
        p = Pinned(classes={"CharacterBody2D": W})
        self.assertIn("disable_physics_2d", problems(p, 'disable_physics_2d = "yes"\n')[0])

    def test_commented_out_option_does_not_count(self):
        self.assertEqual(problems(Pinned(classes={"Area2D": W}), '# disable_physics_2d = "yes"  # CANDIDATE\n'), [])

    def test_build_profile_disables_a_pinned_class(self):
        self.assertIn("build profile disables PopupMenu", problems(Pinned(classes={"PopupMenu": W}), "", ["PopupMenu"])[0])

    def test_module_of_a_pinned_class_is_off(self):
        self.assertIn("module_regex_enabled", problems(Pinned(classes={"RegEx": W}), 'modules_enabled_by_default = "no"\n')[0])

    def test_or_guard_needs_all_options_set(self):
        p = Pinned(classes={"PhysicsMaterial": W})
        self.assertEqual(problems(p, 'disable_physics_2d = "yes"\n'), [])
        self.assertEqual(len(problems(p, 'disable_physics_2d = "yes"\ndisable_physics_3d = "yes"\n')), 1)

    def test_deprecated_is_inverted(self):
        p = Pinned(classes={"TileMap": W})
        self.assertEqual(problems(p, 'deprecated = "yes"\n'), [])
        self.assertIn('deprecated = "no"', problems(p, 'deprecated = "no"\n')[0])

    def test_pinned_feature_and_module(self):
        p = Pinned(options={"disable_xr": W}, modules={"webp": W})
        self.assertEqual(len(problems(p, 'disable_xr = "yes"\nmodules_enabled_by_default = "no"\n')), 2)


if __name__ == "__main__":
    unittest.main()
