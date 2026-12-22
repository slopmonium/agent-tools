import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import call


class ReadRequests(unittest.TestCase):
    def test_pairs_tools_with_their_arguments(self):
        self.assertEqual(call.read_requests(["look", '{"mode": "camera"}', "get_scene_info", "{}"]),
                         [("look", {"mode": "camera"}), ("get_scene_info", {})])

    def test_code_is_taken_as_it_is(self):
        self.assertEqual(call.read_requests([call.CODE_TOOL, "{'a': 1}"]), [(call.CODE_TOOL, {"code": "{'a': 1}"})])

    def test_code_from_a_file(self):
        with tempfile.TemporaryDirectory() as folder:
            script = pathlib.Path(folder, "model.py")
            script.write_text("print(1)")
            self.assertEqual(call.read_arguments(call.CODE_TOOL, f"@{script}"), {"code": "print(1)"})

    def test_a_tool_without_arguments_is_refused(self):
        with self.assertRaises(SystemExit):
            call.read_requests(["look"])


class FreeName(unittest.TestCase):
    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as name:
            folder = pathlib.Path(name)
            first = call.free_name(folder, "look", "image/png")
            first.touch()
            self.assertNotEqual(call.free_name(folder, "look", "image/png"), first)


if __name__ == "__main__":
    unittest.main()
