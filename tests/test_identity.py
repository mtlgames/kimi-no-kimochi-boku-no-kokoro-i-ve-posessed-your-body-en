"""Prove a fresh, unedited unpack and repack preserves both raw tracks."""
import filecmp
import tempfile
import unittest
from pathlib import Path

import build


class Identity(unittest.TestCase):
    def test_rebuild(self):
        rom = build.ROOT / "rom"
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            build.build(output)
            cue = (output / "kimi_en.cue").read_text(encoding="ascii")
            original = next(rom.glob("*.cue")).read_text(encoding="utf-8-sig")
            for number, name in enumerate(("kimi_en.bin", "kimi_en_track2.bin"), 1):
                source, = rom.glob(f"* (Track {number}).bin")
                self.assertTrue(filecmp.cmp(source, output / name, shallow=False),
                                f"Track {number} differs from {source.name}")
                cue = cue.replace(f'"{name}"', f'"{source.name}"')
            self.assertEqual(build.cue_lines(cue), build.cue_lines(original))
