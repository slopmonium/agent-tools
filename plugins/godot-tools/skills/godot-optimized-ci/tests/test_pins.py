import unittest

from helpers import fake_api
from gdscript_tokenizer import tokenize
import pins


class ParseTest(unittest.TestCase):
    def test_comment_forms(self):
        self.assertEqual(pins.parse_comment(" godot-ci: keep Area2D, RegEx"), ["Area2D", "RegEx"])
        self.assertEqual(pins.parse_comment("# godot-ci: keep physics_2d xr"), ["physics_2d", "xr"])  # doc comment
        self.assertEqual(pins.parse_comment(" godot-ci: keep none"), [])
        self.assertIsNone(pins.parse_comment(" keep Area2D"))
        self.assertIsInstance(pins.parse_comment(" godot-ci: keep"), str)
        self.assertIsInstance(pins.parse_comment(" godot-ci: kep Area2D"), str)
        self.assertIsInstance(pins.parse_comment(" godot-ci: keep none, Area2D"), str)

    def test_keep_file(self):
        self.assertEqual(pins.parse_keep_file("# c\nArea2D  # why\n\nbad-name\n"),
                         [("Area2D", 2), ("not a name: bad-name", 4)])

    def test_a_pin_inside_a_string_is_not_a_pin(self):
        self.assertEqual(pins.pin_comments(tokenize('var s = "# godot-ci: keep Area2D"\n')), [])


class CoverageTest(unittest.TestCase):
    def test_trailing_and_above(self):
        src = "a()  # godot-ci: keep none\n# godot-ci: keep Area2D\n# more words\nb()\n\n# godot-ci: keep none\n\nc()\n"
        self.assertEqual(pins.covered_lines(tokenize(src)), {1, 4})  # a blank line ends a pin's reach


class ResolveTest(unittest.TestCase):
    def test_kinds(self):
        api = fake_api()
        self.assertEqual(pins.resolve("Area2D", api), ("class", "Area2D"))
        self.assertEqual(pins.resolve("physics_2d", api), ("feature", "disable_physics_2d"))
        self.assertEqual(pins.resolve("regex", api), ("module", "regex"))
        self.assertEqual(pins.resolve("webp", api), ("module", "webp"))  # a module without classes
        self.assertIsNone(pins.resolve("Area2d", api))
        self.assertIsNone(pins.resolve("@GDScript", api))


if __name__ == "__main__":
    unittest.main()
