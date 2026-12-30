"""Unit tests for Phase 2 debug tools: save.py checksums/layout, scenes.tsv/warp.lua sync, and view_strings.py."""
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save as save_mod  # noqa: E402
import view_strings  # noqa: E402


def make_synthetic_mcd() -> bytearray:
    """Build a minimal valid 128 KB PS1 .mcd with a BISLPS-02271 block in slot 1."""
    mcd = bytearray(save_mod.MCD_SIZE)
    mcd[0:2] = b"MC"
    mcd[0x7F] = ord("M") ^ ord("C")
    # Directory frame 1
    off = save_mod.FRAME_SIZE
    struct.pack_into("<IIH", mcd, off, 0x51, save_mod.BLOCK_SIZE, 0xFFFF)
    mcd[off + 0x0A : off + 0x0A + len(save_mod.GAME_ID)] = save_mod.GAME_ID
    save_mod.fix_dir_xor(mcd, 1)
    # Block 1 data
    blk = bytearray(save_mod.BLOCK_SIZE)
    blk[0:2] = b"SC"
    blk[2] = 0x11
    blk[3] = 0x01
    struct.pack_into("<I", blk, save_mod.OFF_SLOT_USED, 1)
    slot = bytearray(save_mod.SLOT_SIZE)
    struct.pack_into("<I", slot, 0x04, 1)  # g_loadflag
    struct.pack_into("<4H", slot, 0x10, 9, 2, 4, 1)
    save_mod.write_fixed_str(slot, 0x22, 16, "_MAP_SYS", "ascii")
    save_mod.write_fixed_str(slot, 0x32, 16, "憑太", "shift_jis")
    save_mod.write_fixed_str(slot, 0x42, 16, "天童", "shift_jis")
    struct.pack_into("<3I", slot, 0x98 + 0x2A * 4, 2, 1, 4)
    blk[save_mod.OFF_SLOTS_BASE : save_mod.OFF_SLOTS_BASE + save_mod.SLOT_SIZE] = slot
    save_mod.fix_block_checksums(blk)
    mcd[save_mod.BLOCK_SIZE : 2 * save_mod.BLOCK_SIZE] = blk
    return mcd


class DebugToolsTests(unittest.TestCase):
    def test_save_checksum_and_edit_roundtrip(self):
        mcd = make_synthetic_mcd()
        self.assertEqual(save_mod.verify_mcd(mcd), [])
        with tempfile.TemporaryDirectory() as td:
            base = Path(td) / "base.mcd"
            out = Path(td) / "edited.mcd"
            base.write_bytes(mcd)
            rc = save_mod.main([
                "edit", str(base), str(out),
                "--day", "18", "--wday", "6", "--time", "3",
                "--family", "天童", "--first", "憑太",
                "--var", "4=7", "--flag", "0x35=1", "--unlock-all", "--copy-to-clear",
            ])
            self.assertEqual(rc, 0)
            edited = out.read_bytes()
            self.assertEqual(save_mod.verify_mcd(edited), [])
            blk = edited[save_mod.BLOCK_SIZE : 2 * save_mod.BLOCK_SIZE]
            info = save_mod.decode_slot(blk[save_mod.OFF_SLOTS_BASE : save_mod.OFF_SLOTS_BASE + save_mod.SLOT_SIZE])
            self.assertEqual((info["day"], info["wday"], info["time_slot"]), (18, 6, 3))
            self.assertEqual((info["var_day"], info["var_wday"], info["var_time"]), (18, 6, 3))
            self.assertEqual(info["var_ending"], 7)
            self.assertEqual(info["ending_cnt"], 15)
            # Corrupt one byte and ensure verify_mcd catches it
            bad = bytearray(edited)
            bad[save_mod.BLOCK_SIZE + save_mod.OFF_SLOTS_BASE + 0x12] ^= 0xFF
            self.assertTrue(save_mod.verify_mcd(bad))

    def test_scenes_tsv_matches_warp_lua(self):
        warp_src = (ROOT / "tools/debug/warp.lua").read_text(encoding="utf-8")
        defined = set(re.findall(r"^\s{2}([a-z0-9_]+)\s*=\s*\{", warp_src, re.MULTILINE))
        scenes_tsv = ROOT / "tools/debug/scenes.tsv"
        rows = []
        for raw in scenes_tsv.read_text(encoding="utf-8").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            self.assertIn(len(parts), (2, 3), f"bad scenes.tsv line: {raw!r}")
            name, flag = parts[0], parts[1]
            addr_s, val_s = flag.split("=", 1)
            addr, val = int(addr_s, 16), int(val_s, 16)
            self.assertTrue(0x80000000 <= addr < 0x80200000)
            self.assertTrue(0 <= val <= 0xFF)
            self.assertIn(name, defined, f"{name} in scenes.tsv not defined in warp.lua")
            rows.append(name)
        self.assertGreaterEqual(len(rows), 25)
        self.assertEqual(len(rows), len(set(rows)), "duplicate scene names in scenes.tsv")

    def test_view_strings_extract(self):
        scr = ROOT / "work/disc/tree/SCR.NFP"
        if not scr.exists():
            self.skipTest("work/disc/tree/SCR.NFP not unpacked")
        msgs = view_strings.extract_spc_messages("C0001012", scr)
        self.assertGreater(len(msgs), 10)
        self.assertEqual(msgs[0][0], "C0001012_0000")
        self.assertNotIn(b"@V", msgs[0][1])


if __name__ == "__main__":
    unittest.main()
