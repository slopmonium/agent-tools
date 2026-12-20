import unittest

from helpers import sys  # noqa: F401
from resource_parser import parse

SCENE = '''[gd_scene load_steps=3 format=3 uid="uid://x"]

[ext_resource type="Script" path="res://a.gd" id="1"]

[sub_resource type="GDScript" id="2"]
script/source = "extends Node
func f():
	print(\\"Area2D\\")
"

[node name="Root" type="Node2D"]
script = ExtResource("1")

[node name="Label" type="Label" parent="."]
text = "RigidBody2D ] [ and a \\"quote\\""
points = PackedVector2Array(0, 0,
  1, 1)
'''


class ResourceParserTest(unittest.TestCase):
    def test_headers_and_types(self):
        secs = [s for s in parse(SCENE) if s.tag]
        self.assertEqual([(s.tag, s.attr("type")) for s in secs],
                         [("gd_scene", None), ("ext_resource", "Script"), ("sub_resource", "GDScript"),
                          ("node", "Node2D"), ("node", "Label")])

    def test_multiline_string_and_brackets_inside_strings(self):
        label = [s for s in parse(SCENE) if s.attr("name") == "Label"][0]
        keys = [k for k, _, _ in label.props]
        self.assertEqual(keys, ["text", "points"])
        self.assertEqual(label.props[0][1][0].value, 'RigidBody2D ] [ and a "quote"')

    def test_builtin_script_source_is_one_string(self):
        sub = [s for s in parse(SCENE) if s.tag == "sub_resource"][0]
        key, toks, _ = sub.props[0]
        self.assertEqual(key, "script/source")
        self.assertIn('print("Area2D")', toks[0].value)

    def test_project_settings_and_object_values(self):
        text = '''config_version=5

[input]

jump={
"deadzone": 0.5,
"events": [Object(InputEventJoypadButton,"resource_local_to_scene":false,"button_index":0)]
}

[display]

window/size/viewport_width=64
'''
        secs = parse(text)
        self.assertEqual([s.tag for s in secs], ["", "input", "display"])
        jump = secs[1].props[0]
        self.assertEqual(jump[0], "jump")
        values = [t.value for t in jump[1]]
        self.assertIn("InputEventJoypadButton", values)
        self.assertEqual(secs[2].props[0][0], "window/size/viewport_width")


if __name__ == "__main__":
    unittest.main()
