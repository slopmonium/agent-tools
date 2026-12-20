import unittest

from helpers import fake_api, make_project
import project_scan
from feature_rules import CANDIDATE, decide


def audit(files):
    return decide(project_scan.scan(make_project(files)), fake_api())


def opt(d, name):
    return d.options.get(name, (None, ""))[0]


class FalsePositiveTest(unittest.TestCase):
    """Things that used to switch features on and must not any more."""

    def test_comments_and_doc_comments(self):
        d = audit({"a.gd": "extends Node\n# uses Area2D and RigidBody2D\n## CharacterBody3D\n"})
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")
        self.assertEqual(opt(d, "disable_physics_3d"), "yes")

    def test_member_shared_with_an_always_on_class(self):
        d = audit({"a.gd": "extends Node\nconst Foo = preload(\"res://foo.gd\")\nfunc f():\n\tFoo.new()\n"})
        self.assertNotIn("module_mono_enabled", d.options)

    def test_strings_are_ignored(self):
        d = audit({"a.gd": 'extends Node\nfunc f():\n\tprint("Area2D")\n'})
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")
        self.assertEqual((d.warnings, d.errors), ([], []))

    def test_label_text_in_scene_is_ignored(self):
        d = audit({"s.tscn": '[gd_scene format=3]\n\n[node name="L" type="Label"]\ntext = "RigidBody2D"\n'})
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")
        self.assertEqual((d.warnings, d.errors), ([], []))

    def test_user_class_names_that_look_like_engine_ones(self):
        d = audit({"p.gd": "class_name PlayerBody2D\nextends Node2D\nvar audio_stream_cache = 1\n"})
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")
        self.assertEqual(opt(d, "alsa"), "no")

    def test_user_declared_member_names_are_not_engine_members(self):
        d = audit({"m.gd": "extends Node\nfunc move_and_slide():\n\tpass\nfunc g(body_entered):\n\tmove_and_slide()\n\tbody_entered.x()\n"})
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")
        self.assertEqual(opt(d, "disable_physics_3d"), "yes")

    def test_global_function_is_not_a_member(self):
        d = audit({"r.gd": "extends Node\nfunc f():\n\tfor i in range(3):\n\t\tpass\n"})
        self.assertEqual(opt(d, "disable_advanced_gui"), CANDIDATE)

    def test_ambiguous_member_with_a_core_class_is_ignored(self):
        d = audit({"p.gd": "extends Node\nfunc f(x):\n\tx.play()\n"})
        self.assertEqual(opt(d, "alsa"), "no")


class DetectionTest(unittest.TestCase):
    def test_extends_and_type_hints(self):
        d = audit({"c.gd": "extends CharacterBody2D\nvar a: Area2D\n"})
        self.assertNotIn("disable_physics_2d", d.options)
        self.assertEqual(opt(d, "disable_physics_3d"), "yes")
        self.assertIn("module_godot_physics_2d_enabled", d.options)

    def test_scene_node_type(self):
        d = audit({"s.tscn": '[gd_scene format=3]\n\n[node name="A" type="Area2D"]\n'})
        self.assertNotIn("disable_physics_2d", d.options)

    def test_builtin_script_in_scene_is_code(self):
        d = audit({"s.tscn": '[gd_scene format=3]\n\n[sub_resource type="GDScript" id="1"]\n'
                             'script/source = "extends Node\nvar r := RegEx.new()\n"\n\n[node name="N" type="Node"]\n'})
        self.assertEqual(opt(d, "module_regex_enabled"), "yes")

    def test_untyped_member_keeps_both_candidates(self):
        d = audit({"u.gd": "extends Node\nfunc f(b):\n\tb.move_and_slide()\n"})
        self.assertNotIn("disable_physics_2d", d.options)
        self.assertNotIn("disable_physics_3d", d.options)

    def test_untyped_member_resolved_by_a_used_class(self):
        d = audit({"u.gd": "extends Node\nvar a: Area2D\nfunc f(b):\n\tb.body_entered.connect(f)\n"})
        self.assertNotIn("disable_physics_2d", d.options)
        self.assertEqual(opt(d, "disable_physics_3d"), "yes")

    def test_or_guard_shared_class(self):
        d = audit({"m.gd": "extends Node\nvar m := PhysicsMaterial.new()\n"})
        self.assertNotIn("disable_physics_2d", d.options)
        self.assertNotIn("disable_physics_3d", d.options)
        d = audit({"m.gd": "extends CharacterBody2D\nvar m := PhysicsMaterial.new()\n"})
        self.assertEqual(opt(d, "disable_physics_3d"), "yes")

    def test_joypad_from_input_map(self):
        d = audit({"project.godot": 'config_version=5\n\n[input]\n\njump={\n"events": [Object(InputEventJoypadButton,"button_index":0)]\n}\n'})
        self.assertEqual(opt(d, "sdl"), "yes")

    def test_joypad_from_member(self):
        d = audit({"j.gd": "extends Node\nfunc f():\n\tprint(Input.get_joy_name(0))\n"})
        self.assertEqual(opt(d, "sdl"), "yes")

    def test_audio_file_enables_its_module_and_dependency(self):
        d = audit({"a.gd": "extends Node\n", "music.ogg": ""})
        self.assertEqual(opt(d, "module_vorbis_enabled"), "yes")
        self.assertEqual(opt(d, "module_ogg_enabled"), "yes")
        self.assertEqual(opt(d, "alsa"), "yes")

    def test_javascript_eval_pair(self):
        self.assertEqual(opt(audit({"w.gd": "extends Node\nfunc f():\n\tJavaScriptBridge.eval('1')\n"}), "javascript_eval"), "yes")
        self.assertEqual(opt(audit({"w.gd": "extends Node\n# JavaScriptBridge.eval(\n"}), "javascript_eval"), "no")

    def test_tileset_physics_layer(self):
        d = audit({"t.tres": '[gd_resource type="TileSet" format=3]\n\n[resource]\nphysics_layer_0/collision_layer = 1\n'})
        self.assertNotIn("disable_physics_2d", d.options)

    def test_tile_collision_member(self):
        d = audit({"t.gd": "extends TileMapLayer\nfunc f(d):\n\td.get_collision_polygons_count(0)\n"})
        self.assertNotIn("disable_physics_2d", d.options)

    def test_deprecated_class_keeps_deprecated_shims(self):
        self.assertEqual(opt(audit({"t.gd": "extends TileMap\n"}), "deprecated"), "yes")
        self.assertEqual(opt(audit({"t.gd": "extends Node\n"}), "deprecated"), "no")

    def test_unpinned_classdb_instantiate_is_an_error(self):
        d = audit({"c.gd": 'extends Node\nfunc f():\n\tClassDB.instantiate("Area2D")\n'})
        self.assertEqual([str(w) for w, _ in d.errors], ["c.gd:3"])
        self.assertIn('"Area2D"', d.errors[0][1])  # the literal is suggested, not used
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")

    def test_complex_script_text(self):
        d = audit({"l.tscn": '[gd_scene format=3]\n\n[node name="L" type="Label"]\ntext = "שלום"\n'})
        self.assertEqual(opt(d, "module_text_server_adv_enabled"), "yes")
        self.assertNotIn("module_text_server_fb_enabled", d.options)

    def test_options_absent_from_this_version_are_not_emitted(self):
        api = fake_api()
        del api.guards["XRNode3D"]  # this "version" has no XR guard
        d = decide(project_scan.scan(make_project({"a.gd": "extends Node\n"})), api)
        self.assertNotIn("disable_xr", d.options)
        self.assertIn(("XR", "n/a", "disable_xr does not exist in this Godot version"), d.findings)


class PinTest(unittest.TestCase):
    def test_class_pin_keeps_the_class_and_its_feature(self):
        d = audit({"c.gd": "extends Node\nfunc f(k):\n\t# godot-ci: keep Area2D\n\treturn ClassDB.instantiate(k)\n"})
        self.assertEqual(d.errors, [])
        self.assertNotIn("disable_physics_2d", d.options)
        self.assertEqual(list(d.pins.classes), ["Area2D"])
        self.assertIn("pinned at c.gd:3", d.used_classes["Area2D"])

    def test_feature_and_module_pins(self):
        d = audit({"c.gd": "extends Node\nfunc f(t):\n\treturn str_to_var(t)  # godot-ci: keep physics_3d, regex\n"})
        self.assertEqual(d.errors, [])
        self.assertNotIn("disable_physics_3d", d.options)
        self.assertEqual(opt(d, "module_regex_enabled"), "yes")
        self.assertEqual(opt(d, "module_godot_physics_3d_enabled"), "yes")

    def test_keep_none_acknowledges_without_keeping(self):
        d = audit({"c.gd": "extends Node\nfunc f(t):\n\t# godot-ci: keep none\n\treturn str_to_var(t)\n"})
        self.assertEqual(d.errors, [])
        self.assertEqual(opt(d, "disable_physics_2d"), "yes")

    def test_unknown_and_bad_pins_are_errors(self):
        d = audit({"c.gd": "extends Node\n# godot-ci: keep Area2d\n# godot-ci: kep Area2D\n"})
        self.assertEqual([str(w) for w, _ in d.errors], ["c.gd:2", "c.gd:3"])

    def test_keep_file(self):
        d = audit({"build/keep.txt": "# data-driven enemies\nRigidBody2D\n\nnavigation_3d  # pathing mods\n"})
        self.assertEqual(d.errors, [])
        self.assertNotIn("disable_physics_2d", d.options)
        self.assertNotIn("disable_navigation_3d", d.options)
        self.assertEqual(str(d.pins.classes["RigidBody2D"]), "build/keep.txt:2")


if __name__ == "__main__":
    unittest.main()
