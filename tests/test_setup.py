"""Repo wiring that every later test relies on."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Setup(unittest.TestCase):
    def test_rom_sha1_lists_both_tracks(self):
        rows = [r for r in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if r and r[0] != "#"]
        self.assertEqual(len(rows), 2)
        for r in rows:
            self.assertRegex(r, re.compile(r"^[0-9a-f]{40}  rom/.+\.bin$"))


if __name__ == "__main__":
    unittest.main()
