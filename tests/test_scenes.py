"""The rebuilt scripts: the row measure is the encoder's, and tools/align.py refuses every unplanned change."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import align  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import scenes  # noqa: E402
import textform  # noqa: E402
import unpack  # noqa: E402

NAME = "A0034008.SPC"


class Measure(unittest.TestCase):
    def test_row_width_is_the_encoded_width(self):
        font = latin.Font(bytearray(0x40000))
        for row in ("abc", "a☆b", "I'll ☆ go", "①②", "yeah? ○", " x♪", "plain text row"):
            self.assertEqual(textform.cells(row), len(scenes.encode_row(row, font)), row)

    def test_wrap_counts_padding_before_a_symbol(self):
        # 33 letters and a symbol: by characters 35, on screen 18 cells
        row = "a" * 31 + " b ☆"
        self.assertEqual(textform.cells(row), 36)
        self.assertEqual(textform.wrap(row, 34), ["a" * 31 + " b", "☆"])


class Alignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        unpack.unpack()
        cls.old = extract.members(unpack.TREE / "SCR.NFP")[NAME]
        font = latin.Font(bytearray(extract.members(unpack.TREE / "SYS.NFP")["FNT15X15.DAT"]))
        entries = list(extract.scenario(NAME, cls.old))
        cls.messages, cls.literals, _, _ = align.plan(NAME, entries, english.translations(), iter(insert.SECRET))
        edits = {offset: scenes.encode_row(text, font) for offset, text in cls.literals.items()}
        cls.new = scenes.rewrite(cls.old, edits, scenes.paginate(cls.old, cls.messages, font))
        cls.pairs = {code: pair for pair, code in font.codes.items()}

    def walk(self, new):
        return align.walk(self.old, bytes(new), self.messages, self.literals, self.pairs)

    def test_planned_changes_pass(self):
        found, _ = self.walk(self.new)
        self.assertLessEqual(set(self.messages), {pc for pc, *_ in found})

    def test_corrupted_header(self):
        for at in (0, 3, 8, 16):
            broken = bytearray(self.new)
            broken[at] ^= 0x20
            with self.assertRaises(ValueError, msg=f"byte {at}"):
                self.walk(broken)

    def rebuilt_message(self):
        """(start, syscall) file offsets of the first rebuilt call of the first translated message."""
        found, moved = self.walk(self.new)
        pc, _, sites = next(f for f in found if f[0] in self.messages)
        start = moved[pc]
        if align.Module(self.new).clear(start) is not None:  # a clear added ahead of the message
            start += 12
        return align.CODE + start, align.CODE + sites[0]

    def assert_refused(self, at, value):
        broken = bytearray(self.new)
        broken[at:at + len(value)] = value
        self.assertNotEqual(bytes(broken), self.new)
        with self.assertRaises(ValueError, msg=f"{value.hex()} at {at:#x}"):
            self.walk(broken)

    def test_changed_message_operands(self):
        start, site = self.rebuilt_message()
        lea = start + align.Module(self.new).size(start - align.CODE)
        self.assertEqual(self.new[lea + 6:lea + 8], b"\x28\0")
        self.assert_refused(lea + 7, b"\x01")  # PUSH another register
        for at in (lea + 1, site + 1, site + 6):  # LEA's register, the syscall's and the next instruction's operand
            self.assert_refused(at, bytes([self.new[at] ^ 1]))

    def test_changed_pauses(self):
        waits = [at for at in range(len(self.new)) if self.new[at:at + 2] in align.WAITS]
        self.assertTrue(waits)
        for at in waits:  # every pause, the closing ones included: the other kind, then none
            other = b"\x81\xa5" if self.new[at:at + 2] == b"\x81\x9c" else b"\x81\x9c"
            self.assert_refused(at, other)
            self.assert_refused(at, b"\x81\x40")

    def test_changed_jump_and_text(self):
        module = align.Module(self.new)
        pc = 0
        while module.code[pc] not in (0x11, 0x12, 0x13):
            pc += module.size(pc)
        broken = bytearray(self.new)
        at = align.CODE + pc + module.size(pc) - 4
        struct.pack_into("<I", broken, at, 0)
        with self.assertRaises(ValueError):
            self.walk(broken)
        drawn = next(code for code, pair in self.pairs.items() if pair == "th")
        broken = bytearray(self.new)
        broken[broken.index(drawn)] ^= 1
        with self.assertRaises(ValueError):
            self.walk(broken)


if __name__ == "__main__":
    unittest.main()
