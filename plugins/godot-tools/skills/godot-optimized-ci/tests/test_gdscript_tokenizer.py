import unittest

from helpers import sys  # noqa: F401  (sets sys.path)
from gdscript_tokenizer import tokenize


def kinds(src):
    return [(t.kind, t.value) for t in tokenize(src) if t.kind not in ("NEWLINE", "COMMENT")]


class TokenizerTest(unittest.TestCase):
    def test_comments_are_comment_tokens(self):
        toks = [(t.kind, t.value, t.line) for t in tokenize("var x # Area3D\n## doc\r\n") if t.kind == "COMMENT"]
        self.assertEqual(toks, [("COMMENT", " Area3D", 1), ("COMMENT", "# doc", 2)])

    def test_comments_produce_no_code(self):
        self.assertEqual(kinds("# Area2D\n## doc RigidBody2D\nvar x # Area3D"), [("IDENT", "var"), ("IDENT", "x")])

    def test_string_forms(self):
        toks = [t for t in tokenize('"a\\"b" \'c\' r"d\\e" &"Name" ^"Path" """x\ny"""') if t.kind == "STRING"]
        self.assertEqual([(t.value, t.prefix) for t in toks],
                         [('a"b', ""), ("c", ""), ("d\\e", "r"), ("Name", "&"), ("Path", "^"), ("x\ny", "")])

    def test_hash_inside_string_is_not_a_comment(self):
        self.assertEqual(kinds('var s = "#Area2D" + x'),
                         [("IDENT", "var"), ("IDENT", "s"), ("OP", "="), ("STRING", "#Area2D"), ("OP", "+"), ("IDENT", "x")])

    def test_triple_quoted_string_spans_lines_and_keeps_line_numbers(self):
        toks = tokenize('a = """1\n2\n3"""\nb')
        self.assertEqual([t.line for t in toks if t.kind == "IDENT"], [1, 4])

    def test_node_paths_and_modulo(self):
        self.assertEqual(kinds("$A/B; $\"C/D\"; %U; x %y; return %V"),
                         [("NODEPATH", "A/B"), ("OP", ";"), ("NODEPATH", "C/D"), ("OP", ";"), ("NODEPATH", "U"),
                          ("OP", ";"), ("IDENT", "x"), ("OP", "%"), ("IDENT", "y"), ("OP", ";"),
                          ("IDENT", "return"), ("NODEPATH", "V")])

    def test_numbers_and_annotations(self):
        self.assertEqual(kinds("@export_range(0, 1) var v = 0x1F + 1_000.5e-3 + .5"),
                         [("ANNOTATION", "export_range"), ("OP", "("), ("NUMBER", "0"), ("OP", ","), ("NUMBER", "1"),
                          ("OP", ")"), ("IDENT", "var"), ("IDENT", "v"), ("OP", "="), ("NUMBER", "0x1F"), ("OP", "+"),
                          ("NUMBER", "1_000.5e-3"), ("OP", "+"), ("NUMBER", ".5")])

    def test_line_continuation(self):
        toks = tokenize("a = 1 + \\\n  2\nb")
        self.assertEqual([t.line for t in toks if t.kind == "IDENT"], [1, 3])

    def test_unterminated_string_does_not_swallow_the_file(self):
        self.assertIn(("IDENT", "after"), kinds('var s = "oops\nafter'))

    def test_unicode_identifiers(self):
        self.assertEqual(kinds("var café = 1"), [("IDENT", "var"), ("IDENT", "café"), ("OP", "="), ("NUMBER", "1")])


if __name__ == "__main__":
    unittest.main()
