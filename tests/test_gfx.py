"""The English graphics: every surveyed image is redrawn, sizes hold, and the menu sprite records match the originals."""
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import extract  # noqa: E402
import gfx  # noqa: E402
import patches  # noqa: E402
import tim  # noqa: E402

TREE = ROOT / "work" / "disc" / "tree"


class SignFaces(unittest.TestCase):
    """The erase modes for signs: the lettering goes, the shading stays, nothing outside the outline changes."""

    def sign(self, across):
        y, x = np.mgrid[:30, :60]
        face = np.stack([120 + (x if across else 3 * y)] * 3, 2).astype(np.uint8)
        painted = face.copy()
        painted[10:20:3, 15:45] = 20
        inside = np.zeros(face.shape[:2], np.uint8)
        inside[4:26, 5:55] = 1
        return face, painted, inside

    def test_flat_and_rows(self):
        for across, erase in ((True, gfx.flat_face), (False, gfx.row_face)):
            face, painted, inside = self.sign(across)
            erase(painted, inside, 25, 1)
            self.assertLessEqual(np.abs(painted.astype(int) - face).max(), 12, erase.__name__)
            self.assertTrue((painted[inside == 0] == face[inside == 0]).all())


@unittest.skipUnless(TREE.exists(), "run tools/unpack.py first")
class Graphics(unittest.TestCase):
    def test_survey_is_redrawn(self):
        run = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "gfx.py"), "--check"], capture_output=True,
                             text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_replace_keeps_the_rest(self):
        source = gfx.Source(TREE)
        new = gfx.redrawn(source, ["title"])
        members = dict(source.archive("SYS"))
        before = {name: bytes(data) for name, data in members.items()}
        gfx.replace(members, "SYS", new)
        self.assertEqual([n for n in before if bytes(members[n]) != before[n]], ["TITLE.PAK"])
        old, now = tim.pak_entries(before["TITLE.PAK"]), tim.pak_entries(members["TITLE.PAK"])
        self.assertEqual({n: len(d) for n, d in old.items()}, {n: len(d) for n, d in now.items()})
        self.assertEqual(sorted(n for n in old if bytes(old[n]) != bytes(now[n])), sorted(n.split("/")[2] for n in new))

    def test_sprite_records(self):
        exe = bytearray((TREE / extract.EXE).read_bytes())
        size = len(exe)
        table = (ROOT / "gfx" / "cells.txt").read_text(encoding="utf-8")
        self.assertEqual(patches.sprites(exe, table), 16)
        self.assertEqual(len(exe), size)


if __name__ == "__main__":
    unittest.main()
