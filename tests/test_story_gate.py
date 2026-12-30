"""The story gate binds each verdict to the reviewed text; picture labels follow the script's flow, not the file order."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import branches  # noqa: E402
import phase6  # noqa: E402
import scenes  # noqa: E402
import spc  # noqa: E402


def sha1(text):
    return hashlib.sha1(text.encode()).hexdigest()


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fresh, self.story = Path(self.tmp.name, "fresh"), Path(self.tmp.name, "story")
        self.write(self.fresh / "01_a.txt", "text")
        self.write(self.story / "chapters" / "01_a.txt", "text")
        self.write(self.story / "manifest.tsv", f"01_a\tchapters/01_a.txt\t{sha1('text')}\t1.0\n")
        self.write(self.story / "verdicts" / "01_a.tsv", f"01_a\tok\tread it\t{sha1('text')}\n")

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def bad(self):
        return phase6.current(self.fresh, self.story)

    def test_current(self):
        self.assertEqual(self.bad(), [])

    def test_script_changed_after_the_review(self):
        self.write(self.fresh / "01_a.txt", "new text")
        self.assertTrue(any("changed since its review" in b for b in self.bad()))

    def test_regenerated_chapter_still_needs_a_review(self):
        self.write(self.fresh / "01_a.txt", "new text")
        self.write(self.story / "chapters" / "01_a.txt", "new text")
        self.write(self.story / "manifest.tsv", f"01_a\tchapters/01_a.txt\t{sha1('new text')}\t1.0\n")
        self.assertEqual(self.bad(), ["01_a: changed since its review"])

    def test_fixed_or_unbound_verdicts_do_not_count(self):
        for line in (f"01_a\tfixed\tread it\t{sha1('text')}\n", "01_a\tok\tread it\n"):
            self.write(self.story / "verdicts" / "01_a.tsv", line)
            self.assertEqual(len(self.bad()), 1, line)

    def test_missing_chapter(self):
        self.write(self.fresh / "02_b.txt", "more")
        self.assertEqual(len(self.bad()), 3)


@unittest.skipUnless(branches.SCR.exists(), "run tools/unpack.py first")
class Pictures(unittest.TestCase):
    def test_the_slip_belongs_to_its_own_route(self):
        """C0014081 loads EF003 (Great Curse) at the start of Keigo's route; the other route shows EF001."""
        raw = bytes(branches.scripts()["C0014081.SPC"])
        shown = branches.shown(raw, scenes.flow(raw))
        self.assertEqual([pc for pc, name in shown if name == "EF003"], [0x1644])
        self.assertIn((0x855, "EF001"), shown)
        self.assertTrue({pc for pc, _ in shown} <= {c.pc for c in spc.calls(raw) if c.function == "bgput"})


if __name__ == "__main__":
    unittest.main()
