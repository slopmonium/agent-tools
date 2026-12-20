import os
import tempfile
import unittest

from helpers import sys  # noqa: F401
from engine_api import EngineAPI, _guarded_registrations

CPP = """
	GDREGISTER_CLASS(Node);
#ifndef PHYSICS_2D_DISABLED
	GDREGISTER_CLASS(Area2D);
#ifndef DISABLE_DEPRECATED
	GDREGISTER_CLASS(OldThing2D);
#endif
#endif // PHYSICS_2D_DISABLED
#if !defined(PHYSICS_2D_DISABLED) || !defined(PHYSICS_3D_DISABLED)
	GDREGISTER_CLASS(PhysicsMaterial);
#endif
#ifdef TOOLS_ENABLED
	GDREGISTER_CLASS(EditorOnly);
#else
	GDREGISTER_CLASS(RuntimeOnly);
#endif
#if defined(SOMETHING) && !defined(X)
	GDREGISTER_ABSTRACT_CLASS(Other);
#endif
"""


class EngineApiTest(unittest.TestCase):
    def test_guard_parsing(self):
        got = dict(_guarded_registrations(CPP))
        self.assertEqual(got["Area2D"], [frozenset({"disable_physics_2d"})])
        self.assertEqual(got["OldThing2D"], [frozenset({"disable_physics_2d"}), frozenset({"deprecated"})])
        self.assertEqual(got["PhysicsMaterial"], [frozenset({"disable_physics_2d", "disable_physics_3d"})])
        for unguarded in ("Node", "EditorOnly", "RuntimeOnly", "Other"):
            self.assertNotIn(unguarded, got)

    def test_reads_class_xml_and_modules(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "doc", "classes"))
        os.makedirs(os.path.join(root, "modules", "regex", "doc_classes"))
        os.makedirs(os.path.join(root, "scene"))
        with open(os.path.join(root, "doc", "classes", "Node.xml"), "w") as f:
            f.write('<class name="Node" inherits="Object"><methods><method name="add_child"/></methods>'
                    '<members><member name="name"/></members><signals><signal name="ready"/></signals></class>')
        with open(os.path.join(root, "modules", "regex", "doc_classes", "RegEx.xml"), "w") as f:
            f.write('<class name="RegEx" inherits="RefCounted"><methods><method name="search"/></methods></class>')
        with open(os.path.join(root, "doc", "classes", "@GDScript.xml"), "w") as f:
            f.write('<class name="@GDScript"><methods><method name="range"/></methods></class>')
        with open(os.path.join(root, "scene", "register_scene_types.cpp"), "w") as f:
            f.write(CPP)
        api = EngineAPI.from_source(root)
        self.assertEqual(api.classes["Node"].members, {"add_child", "name", "ready"})
        self.assertEqual(api.classes["RegEx"].module, "regex")
        self.assertIn("range", api.globals)
        self.assertNotIn("range", api.member_index)
        self.assertEqual(api.classes_removed_by("disable_physics_2d"), {"Area2D", "OldThing2D"})


if __name__ == "__main__":
    unittest.main()
