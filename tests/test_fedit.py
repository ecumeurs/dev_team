import os
import subprocess
import sys
import tempfile
import unittest

FEDIT = os.path.join(os.path.dirname(__file__), "..", "scripts", "fedit.py")


class FeditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.write("a.txt", "one\ntwo\nthree\n")
        self.write("b.txt", "x\n")

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w") as fh:
            fh.write(text)

    def read(self, name):
        with open(os.path.join(self.dir, name)) as fh:
            return fh.read()

    def run_fedit(self, *blocks):
        text = "".join(f"@@@ file {p}\n@@@ old\n{old}\n@@@ new\n{new}\n" for p, old, new in blocks)
        return subprocess.run([sys.executable, FEDIT], input=text, text=True,
                              capture_output=True, cwd=self.dir)

    def test_file_named_twice_keeps_every_edit(self):
        r = self.run_fedit(("a.txt", "one", "ONE"), ("b.txt", "x", "X"), ("a.txt", "three", "THREE"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("a.txt"), "ONE\ntwo\nTHREE\n")
        self.assertEqual(self.read("b.txt"), "X\n")

    def test_same_file_by_another_path_or_a_link(self):
        os.symlink("a.txt", os.path.join(self.dir, "link.txt"))
        r = self.run_fedit(("a.txt", "one", "ONE"), ("./a.txt", "ONE", "1"), ("link.txt", "two", "TWO"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("a.txt"), "1\nTWO\nthree\n")
        self.assertTrue(os.path.islink(os.path.join(self.dir, "link.txt")))

    def test_a_miss_writes_nothing_anywhere(self):
        r = self.run_fedit(("a.txt", "one", "ONE"), ("b.txt", "x", "X"), ("a.txt", "absent", "y"))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.read("a.txt"), "one\ntwo\nthree\n")
        self.assertEqual(self.read("b.txt"), "x\n")


if __name__ == "__main__":
    unittest.main()
