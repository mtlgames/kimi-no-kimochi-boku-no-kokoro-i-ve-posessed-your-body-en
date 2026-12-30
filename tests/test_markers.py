"""English renderer invariants independent of a disc or emulator."""
import string
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import insert
import latin


class MarkerTests(unittest.TestCase):
    def test_half_cells(self):
        self.assertEqual(len(set(map(tuple, latin.GLYPHS.values()))), 95)
        for letter in latin.GLYPHS:
            bitmap = latin.bitmap(letter * 2)
            self.assertEqual(len(bitmap), 30)
            self.assertTrue(all(not b & 0x83 for b in bitmap))  # 5 ink + 3 clearance
            self.assertEqual(bitmap[::2], bitmap[1::2])
            self.assertEqual(any(bitmap), letter != " ")

    def test_slots(self):
        slots = dict(latin.slots())
        self.assertEqual(len(slots), 6351)
        self.assertEqual(len(set(slots.values())), len(slots))
        for raw, pos in slots.items():
            self.assertEqual(raw.decode("cp932").encode("cp932"), raw)
            self.assertLessEqual(pos + 30, 211204)

    def test_keyboard(self):
        font = latin.Font(bytearray(211204))
        grid = bytearray(16384)
        insert.keyboard(grid, font)
        for name in ("Ryuta", "Tendo"):
            self.assertEqual(len(font.encode(name)), 6)
        for char in string.ascii_letters + string.digits:
            self.assertIn(insert.wide(char), grid[584:818])
        for code in insert.SECRET:
            self.assertLessEqual(len(code), 4)
            self.assertTrue(all(insert.wide(c) in grid[584:818] for c in code))
        for name in ("Ryuta", "Tendo"):
            self.assertIn(font.encode(name[:2]), grid)
            self.assertIn(font.encode(name[2:4]), grid)

    def test_marker_ids(self):
        self.assertEqual(len({insert.token(i) for i in range(1, 12634)}), 12633)
