"""Offline tests of atd-retag: the vote, the names, the deletion of banned tags."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "atd_retag", Path(__file__).resolve().parent.parent / "scripts" / "atd-retag.py")
retag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retag)

NAMES = {"type Result", "Read", "(*Game).due", "a", "b", "c"}


class Decide(unittest.TestCase):
    def vote(self, *picks, most=4):
        return retag.decide([{"x": p} for p in picks], "x", NAMES, most)

    def test_keeps_only_what_every_answer_names(self):
        self.assertEqual(self.vote(["a", "b"], ["b", "c"]), (["b"], None))

    def test_stays_when_answers_share_nothing(self):
        to, why = self.vote(["a"], ["b"])
        self.assertEqual(to, [])
        self.assertTrue(why.startswith("answers differ"))

    def test_stays_when_nothing_fits_or_too_much_does(self):
        self.assertEqual(self.vote([], [])[0], [])
        self.assertEqual(self.vote(["a", "b"], ["a", "b"], most=1)[0], [])

    def test_stays_when_an_answer_leaves_the_atom_out(self):
        self.assertEqual(retag.decide([{"x": ["a"]}, {}], "x", NAMES, 4)[0], [])

    def test_leading_keyword_is_forgiven_an_unknown_name_is_not(self):
        self.assertEqual(self.vote(["Result", "ghost"], ["type Result"]), (["type Result"], None))
        self.assertIsNone(retag.resolve("X", {"type X", "const X"}))


class DropBanned(unittest.TestCase):
    def test_deletes_only_lines_that_hold_nothing_else(self):
        text = ("// @spec-link [[req_a]]\n// @spec-link [[rule_b]]\n"
                "x() // @spec-link [[req_a]]\n/* @spec-link [[req_a]]\n */\n<!-- @spec-link [[req_a]] -->\n")
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.ts"
            f.write_text(text)
            n = retag.drop_banned(f, [[1, "req_a"], [3, "req_a"], [4, "req_a"], [6, "req_a"]])
            self.assertEqual(n, 2)
            self.assertEqual(f.read_text(), "// @spec-link [[rule_b]]\nx() // @spec-link [[req_a]]\n/* @spec-link [[req_a]]\n */\n")


if __name__ == "__main__":
    unittest.main()
