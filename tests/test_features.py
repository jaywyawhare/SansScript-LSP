import os
import tempfile
import unittest

from SansScript_LSP import docs, features
from SansScript_LSP.frontend import Frontend, find_home
from SansScript_LSP.server import diagnostics

FE = Frontend(find_home(os.environ.get("SANSSCRIPT_HOME") or os.path.join(os.path.dirname(__file__), "..", "..", "SansScript")))
PATH = os.path.join(tempfile.gettempdir(), "मुख्य.sans")

PROGRAM = """"सूची" आनीयताम् ।
नित्य सीमा १० भवतु ।
क्रिया द्विगुण (स) ॥ स * २ प्रतिददातु । इति ।
मान अङ्काः सूची स्य परिधिः(१, सीमा) भवतु ।
सूची स्य योगः(अङ्काः) मुद्र्यते ।
"नमः" स्य दीर्घता मुद्र्यताम् ।
परीक्षा "द्विगुण" ॥ (द्विगुण(२) समम् ४) अपेक्ष्यताम् । इति ।
"""


def at(text, needle, offset=0):
    """Line and column of the first needle in text, moved right by offset.
    @return (tuple[int, int])"""
    for n, line in enumerate(text.split("\n")):
        if needle in line:
            return n, line.index(needle) + offset
    raise AssertionError(needle)


class DiagnosticsTest(unittest.TestCase):
    def test_clean_program(self):
        self.assertEqual(diagnostics(FE, PROGRAM, PATH), [])

    def test_unknown_name_suggests(self):
        [d] = diagnostics(FE, "मान गणना १ भवतु ।\nगणन मुद्र्यताम् ।\n", PATH)
        self.assertEqual(d.message, "unknown name 'गणन' (did you mean 'गणना'?)")
        self.assertEqual((d.range.start.line, d.range.start.character, d.range.end.character), (1, 0, 3))

    def test_lexer_error_points_at_column(self):
        [d] = diagnostics(FE, "मान क count भवतु ।\n", PATH)
        self.assertEqual(d.message, "Latin letter 'c': write names in Devanagari")
        self.assertEqual((d.range.start.line, d.range.start.character), (0, 6))

    def test_parse_error_points_at_token(self):
        [d] = diagnostics(FE, "मान क (५ भवतु ।\n", PATH)
        self.assertEqual(d.message, "expected ')', found 'भवतु'")
        self.assertEqual((d.range.start.character, d.range.end.character), (9, 13))

    def test_constant_assignment(self):
        [d] = diagnostics(FE, "नित्य कर १ भवतु ।\n    कर ← २ ।\n", PATH)
        self.assertEqual(d.message, "cannot assign to constant 'कर'")
        self.assertEqual((d.range.start.character, d.range.end.character), (4, 6))

    def test_module_hint(self):
        [d] = diagnostics(FE, '"सूची" आनीयताम् ।\nयोगः([१]) मुद्र्यताम् ।\n', PATH)
        self.assertEqual(d.message, "unknown name 'योगः' (it is in 'सूची': write 'सूची स्य योगः')")


class HoverTest(unittest.TestCase):
    def hover(self, needle, offset=0):
        return features.hover(FE, PROGRAM, PATH, *at(PROGRAM, needle, offset))

    def test_keyword_and_verb_form(self):
        self.assertIn("constant", self.hover("नित्य"))
        self.assertIn("(same as मुद्र्यताम्)", self.hover("मुद्र्यते"))

    def test_module_function(self):
        text = self.hover("योगः")
        self.assertIn("क्रिया योगः", text)
        self.assertIn("सूची.sans", text)

    def test_own_function_and_property(self):
        self.assertIn("क्रिया द्विगुण (स)", self.hover("द्विगुण (स)"))
        self.assertIn("length", self.hover("दीर्घता"))

    def test_builtin_and_pragma(self):
        self.assertIn("builtin", features.hover(FE, "प्रकार(१) मुद्र्यताम् ।", PATH, 0, 1))
        self.assertIn("Devanagari digits", features.hover(FE, "#!देवाङ्काः\n", PATH, 0, 3))


class DefinitionTest(unittest.TestCase):
    def test_own_name(self):
        self.assertEqual(features.definition(FE, PROGRAM, PATH, *at(PROGRAM, "सीमा)")), (PATH, 2))

    def test_module_name(self):
        target, line = features.definition(FE, PROGRAM, PATH, *at(PROGRAM, "परिधिः"))
        self.assertTrue(target.endswith("lib/सूची.sans"))
        with open(target, encoding="utf-8") as f:
            self.assertTrue(f.read().split("\n")[line - 1].startswith("क्रिया परिधिः"))


class CompletionTest(unittest.TestCase):
    def labels(self, text):
        line = text.split("\n")[-1]
        return {c[0] for c in features.completions(FE, text, PATH, text.count("\n"), len(line))}

    def test_module_members(self):
        labels = self.labels('"सूची" आनीयताम् ।\nसूची स्य ')
        self.assertTrue({"योगः", "परिधिः", "छानय"} <= labels)
        self.assertNotIn("दीर्घता", labels)

    def test_properties(self):
        self.assertIn("प्राप्य", self.labels('"क" स्य '))

    def test_names_keywords_builtins(self):
        labels = self.labels(PROGRAM + "द")
        self.assertTrue({"द्विगुण", "सीमा", "अनुसारम्", "दशमलव", "सूची"} <= labels)
        self.assertNotIn("द्विगुण", {c[0] for c in features.completions(FE, PROGRAM, PATH, 6, 0) if c[1] == "test"})


class OutlineTest(unittest.TestCase):
    def test_top_level_definitions(self):
        found = [(d.name, d.kind) for d in FE.outline(PROGRAM, PATH)]
        self.assertEqual(found, [("सीमा", "constant"), ("द्विगुण", "function"), ("अङ्काः", "variable"), ("द्विगुण", "test")])

    def test_unpacking_hides_temporaries(self):
        found = [d.name for d in FE.outline("मान [क, ख] [१, २] भवतु ।\n", PATH)]
        self.assertEqual(found, ["क", "ख"])


class DocsTest(unittest.TestCase):
    def test_every_keyword_and_builtin_is_documented(self):
        words = set(FE.lexer.KEYWORDS) - set(FE.lexer.VERB_FORM_ALIASES)
        self.assertEqual(words - set(docs.KEYWORDS), set())
        builtins = {b for b in FE.resolver.BUILTIN_ARITY if not b.startswith("__")}
        self.assertEqual(builtins - set(docs.BUILTINS), set())
        self.assertEqual(set(FE.lexer.PRAGMAS) - set(docs.PRAGMAS), set())


if __name__ == "__main__":
    unittest.main()
