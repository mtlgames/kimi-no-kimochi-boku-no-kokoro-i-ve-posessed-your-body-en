"""Original 5 by 7 pixel designs, expanded vertically to fit the game's 15 scanlines."""
import string

# Five bits per row, top down. Descenders use the space below the baseline.
SHAPES = """
00000000000000 04040404040004 0a0a0a00000000 0a0a1f0a1f0a0a
040f14140e051e04 19190204081313 0c12140815120d 04040400000000
02040808080402 08040202020408 0004150e150400 0004041f040400
0000000000060408 0000001f000000 00000000000606 01010204081010
0e11131519110e 040c040404040e 0e11010204081f 1e01010601110e
02060a121f0202 1f10101e01011e 0608101e11110e 1f010204080808
0e11110e11110e 0e11110f01020c 00060600000606 0006060000060408
01020408040201 00001f001f0000 10080402040810 0e110102040004
0e11151716100f 0e1111111f1111 1e11111e11111e 0f10101010100f
1e11111111111e 1f10101e10101f 1f10101e101010 0f10101311110f
1111111f111111 0e04040404040e 0702020202120c 11121418141211
1010101010101f 111b1515111111 11191515131111 0e11111111110e
1e11111e101010 0e11111115120d 1e11111e141211 0f10100e01011e
1f040404040404 1111111111110e 111111110a0a04 1111111515150a
11110a040a1111 11110a04040404 1f01020408101f 0e08080808080e
10100804020101 0e02020202020e 040a1100000000 0000000000001f
08040000000000 00000e010f110f 10101e1111111e 00000f1010100f
01010f1111110f 00000e111f100e 0609081c080808 00000f1111110f010e
10101e11111111 04000c0404040e 02000602020202120c 10101214181412
0c04040404040e 00001a15151515 00001e11111111 00000e1111110e
00001e1111111e1010 00000f1111110f0101 00001619101010 00000f100e011e
0008081e080906 0000111111110f 00001111110a04 0000111115150a
0000110a040a11 0000111111110f010e 00001f0204081f 02040408040402
04040404040404 08040402040408 00000815020000
"""


def alphabet():
    result = {}
    for code, shape in zip(range(32, 127), SHAPES.split(), strict=True):
        rows = bytes.fromhex(shape).ljust(9, b"\0")
        assert len(rows) == 9 and max(rows) < 32
        ink = [rows[i] for i in (0, 1, 1, 2, 3, 3, 4, 5, 5, 6, 7, 8)]
        result[chr(code)] = [0, *ink, 0, 0]
    return result


GLYPHS = alphabet()
SPACE = b"\x81\x40"


def bitmap(pair):
    left, right = map(GLYPHS.__getitem__, pair)
    return bytes(v << 2 for row in zip(left, right) for v in row)


def slots():
    # JIS rows 16..47 and 48..83. Leave the custom glyphs at the end alone.
    for start, count, base in [(0x889F, 2965, 0x4DB4), (0x989F, 3390, 0x1A92C)]:
        lead, trail = divmod(start, 256)
        for index in range(count):
            raw = bytes((lead, trail))
            if raw.decode("cp932") not in "天童憑太":
                yield raw, base + 30 * index
            trail += 1
            if trail == 0x7f:
                trail += 1
            if trail == 0xfd:
                lead = 0xe0 if lead == 0x9f else lead + 1
                trail = 0x40


class Font:
    def __init__(self, data, note=None):
        """`note(offset, bytes, writer)` logs each glyph written into `data`."""
        self.data = data
        self.note = note
        self.codes = {"  ": SPACE}
        self.free = slots()
        # A letter and a blank: the first 94 slots, which are all of lead byte 0x88 (patches.CHOICE tests for it).
        for a in map(chr, range(33, 127)):
            self.cell(a + " ")
        assert [code[0] for code in list(self.codes.values())[1:]] == [0x88] * 94
        # Save-stable codes for the name keyboard, including the default names.
        for a in string.ascii_letters:
            for b in string.ascii_lowercase + " ":
                self.cell(a + b)

    def cell(self, pair):
        if pair not in self.codes:
            code, offset = next(self.free, (None, None))
            if not code:
                raise ValueError("out of digraph slots")
            self.data[offset:offset+30] = bitmap(pair)
            if self.note:
                self.note(offset, bitmap(pair), f"glyph {pair!r}".replace("#", "\\x23"))
            self.codes[pair] = code
        return self.codes[pair]

    def encode(self, text):
        return b"".join(self.cell((text[i:i+2]).ljust(2)) for i in range(0, len(text), 2))
