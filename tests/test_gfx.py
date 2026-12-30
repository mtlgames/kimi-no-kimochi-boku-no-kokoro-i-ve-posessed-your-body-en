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
import movie  # noqa: E402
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


class Coverage(unittest.TestCase):
    """The checks that look past "the image changed"."""

    def test_place_left_in_japanese(self):
        old = np.zeros((40, 40, 3), np.uint8)
        new = old.copy()
        new[0:10, 0:10] = 255
        self.assertIsNone(gfx.untouched(old, new, (0, 0, 12, 12)))
        self.assertEqual(gfx.untouched(old, new, (20, 20, 12, 12)), 0)

    def test_cut_glyph(self):
        old = np.zeros((20, 40), np.uint8)
        old[5:9, 4:20] = 3
        for right, cut in ((18, True), (24, False)):
            new = old.copy()
            new[2:12, 2:right] = 0
            found = gfx.loose_ends(old, new, [("0", 2, 2, right - 2, 10)])
            self.assertEqual(bool(found), cut)

    def test_changes_outside(self):
        row = {"erase": "0@2,2,10,10", "text": "A", "box": "14,2,6,10"}
        old = np.zeros((20, 40), np.uint8)
        new = old.copy()
        new[3, 3] = new[3, 15] = 1
        self.assertEqual(gfx.strays(old, new, [row]), 0)
        new[3, 30] = 1
        self.assertEqual(gfx.strays(old, new, [row]), 1)

    def test_movie_cover_joins_the_rows_around_it(self):
        frame = np.full((240, 320, 3), 100, np.uint8)
        frame[210:220, 50:200] = 255
        movie.cover(frame, (0, 201, 320, 28))
        self.assertTrue((frame == 100).all())

    def test_movie_lines_in_order(self):
        todo = list(movie.rows())
        self.assertEqual(movie.check(todo), [])
        self.assertTrue(movie.check([dict(todo[0], last=todo[1]["first"]), *todo[1:]]))
        self.assertTrue(movie.check(todo[1:]))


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
        self.assertEqual(patches.sprites(exe, table), 18)
        self.assertEqual(len(exe), size)

    def test_sprite_at_the_edge_of_its_sheet(self):
        """u + w = 256 wraps to 0 in the console's byte coordinates: "Memories" came out as noise in the game."""
        head, row = "address\tsheet\told\tnew\tnote\n", f"{patches.LOAD:08X}\tA\t0,0,0,0\t%s\tx\n"
        self.assertEqual(patches.sprites(bytearray(64), head + row % "199,232,56,16"), 1)
        for cell in ("200,232,56,16", "0,240,16,16"):
            with self.assertRaises(ValueError):
                patches.sprites(bytearray(64), head + row % cell)


if __name__ == "__main__":
    unittest.main()
