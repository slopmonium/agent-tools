import unittest

from helpers import sys  # noqa: F401  (sets sys.path)
from gdscript_tokenizer import tokenize
import dynamic_sites


def sites(src):
    return [(s.line, s.what.split("(")[0].split(" ")[0]) for s in dynamic_sites.find(tokenize(src))]


class FlaggedTest(unittest.TestCase):
    def test_class_by_name(self):
        self.assertEqual(sites('ClassDB.instantiate(k)\nClassDB.class_exists("X")\n'),
                         [(1, "ClassDB.instantiate"), (2, "ClassDB.class_exists")])
        self.assertEqual(dynamic_sites.find(tokenize('ClassDB.instantiate("Area2D")'))[0].hint, "Area2D")

    def test_loads(self):
        src = ('load(path)\nload("user://save.tres")\nResourceLoader.load(p)\n'
               'load("res://a.tscn")\nload("res://lv/%s.tscn" % n)\nconst L := "res://x.tscn"\nload(L)\ncfg.load(path)\n')
        self.assertEqual(sites(src), [(1, "load"), (2, "load"), (3, "ResourceLoader.load")])

    def test_data_and_code(self):
        src = "str_to_var(t)\nbytes_to_var(b)\nbytes_to_var_with_objects(b)\nJSON.to_native(v, true)\nvar e := Expression.new()\n"
        self.assertEqual([l for l, _ in sites(src)], [1, 3, 4, 5])

    def test_calls_by_name(self):
        src = ('call(m)\nself.call_deferred(m)\ncall("literal")\ncb.call(x)\nobj.has_method(m)\n'
               'obj.has_method("x")\nCallable(obj, m)\nCallable(obj, "x")\n')
        self.assertEqual([l for l, _ in sites(src)], [1, 2, 5, 7])

    def test_comments_and_strings_are_not_sites(self):
        self.assertEqual(sites('# ClassDB.instantiate(k)\nvar s = "str_to_var(t)"\n'), [])

    def test_statement_line_of_a_multi_line_call(self):
        s = dynamic_sites.find(tokenize("var n = foo(\n\ta,\n\tClassDB.instantiate(k))\n"))[0]
        self.assertEqual((s.line, s.statement_line), (3, 1))


if __name__ == "__main__":
    unittest.main()
