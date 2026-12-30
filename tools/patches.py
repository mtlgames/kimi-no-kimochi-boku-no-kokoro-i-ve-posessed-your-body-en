"""Code changes in SLPS_022.71: (address, original word, new word), each checked before it is written."""
import struct

from spc import require

LOAD = 0x8000F800  # address of file offset 0

# Dictionary: records grow from 144 to 192 bytes, so an entry holds a title and five lines of 26 characters.
# The organizer drew five rows 23 pixels apart; it now draws six, 19 apart, in the same area.
DIC_STRIDE = 192
DICTIONARY = [
    (0x80053A88, 0x24430090, 0x244300C0),  # record += 144 -> 192 (count the unlocked entries)
    (0x80053ACC, 0x000418C0, 0x00041840),  # record address: index * 9 * 16 -> index * 3 * 64
    (0x80053AD4, 0x00031100, 0x00031180),
    (0x80053F04, 0x3C0338E3, 0x3C03AAAA),  # file size / 144 -> / 192
    (0x80053F08, 0x34638E39, 0x3463AAAB),
    (0x80053F14, 0x00081142, 0x000811C2),
    (0x80053F28, 0x3C0338E3, 0x3C03AAAA),
    (0x80053F2C, 0x34638E39, 0x3463AAAB),
    (0x80053F38, 0x00081142, 0x000811C2),
    (0x80053F68, 0x000418C0, 0x00041840),
    (0x80053F70, 0x00031100, 0x00031180),
    (0x80054004, 0x24430090, 0x244300C0),
    (0x800545AC, 0x28430005, 0x28430006),  # rows of glyphs to upload
    (0x80055E14, 0x28430005, 0x28430006),  # rows to draw
    (0x80055E54, 0x000520C0, 0x00052080),  # row pitch 16 + 7 -> 16 + 3
]

# Schedule labels: the row is one sprite of 8 cells, now 10 (20 characters), inside the highlight bar. It starts 4
# pixels further left (x 110..270), and the arrow of a slot with several entries moves 10 right (it bounces 0..4 pixels
# from x 270), or it covers characters 19 and 20.
SCHEDULE = [
    (0x80069A5C, 0x24020080, 0x240200A0),
    (0x80069AE4, 0x24020080, 0x240200A0),
    (0x80069AC4, 0x24620044, 0x24620040),  # label x: row + 68 -> 64
    (0x80069F9C, 0x246200D6, 0x246200E0),  # arrow x: row + 214 -> 224
]


# Choices are centred on cells of 17 pixels that hold two English letters, so a row with an odd number of letters stood
# 4 pixels left. 0x8003008C (called only here) counted a row's cells; now it returns the width: 17 a cell, less 8 when
# the last cell is a letter and a blank, which latin.Font keeps on lead byte 0x88. The callers no longer multiply by 17,
# and the prompt uses it too, in place of 0x8001C42C.
CHOICE = [
    (0x8003008C, 0x27BDFFF0, 0x00001021),  # v0 = 0
    (0x80030090, 0xAFBE0008, 0x00003021),  # a2 = 0, lead byte of the last cell
    (0x80030094, 0x03A0F021, 0x90830000),  # next: v1 = *a0
    (0x80030098, 0xAFC40010, 0x00000000),
    (0x8003009C, 0xAFC00000, 0x1060000D),  # 0: end
    (0x800300A0, 0x8FC20010, 0x34050040),
    (0x800300A4, 0x00000000, 0x10650009),  # '@': code
    (0x800300A8, 0x90430000, 0x2C650080),
    (0x800300AC, 0x00000000, 0x14A00004),  # below 0x80: single
    (0x800300B0, 0x14600003, 0x24420011),  # (either way) v0 += 17
    (0x800300B4, 0x00000000, 0x00603021),  # a2 = v1
    (0x800300B8, 0x0800C064, 0x0800C025),  # next, a0 += 2
    (0x800300BC, 0x00000000, 0x24840002),
    (0x800300C0, 0x8FC20010, 0x00003021),  # single: a2 = 0
    (0x800300C4, 0x00000000, 0x0800C025),  # next, a0 += 1
    (0x800300C8, 0x90430000, 0x24840001),
    (0x800300CC, 0x24020040, 0x0800C025),  # code: next, a0 += 5
    (0x800300D0, 0x14620007, 0x24840005),
    (0x800300D4, 0x00000000, 0x34050088),  # end: a2 == 0x88?
    (0x800300D8, 0x8FC20010, 0x14C50002),
    (0x800300DC, 0x00000000, 0x00000000),
    (0x800300E0, 0x24430005, 0x2442FFF8),  # v0 -= 8
    (0x800300E4, 0xAFC30010, 0x03E00008),  # return v0
    (0x800300E8, 0x0800C062, 0x00000000),
    (0x8002F5F8, 0x0C00710B, 0x0C00C023),  # the prompt: jal 0x8003008C
    (0x8002F628, 0x00602821, 0x00000000), (0x8002F62C, 0x00052100, 0x00000000), (0x8002F630, 0x00832021, 0x00602021),
    (0x8002F760, 0x00402821, 0x00000000), (0x8002F764, 0x00052100, 0x00000000), (0x8002F768, 0x00822021, 0x00402021),
    (0x8002F8E4, 0x00402821, 0x00000000), (0x8002F8E8, 0x00052100, 0x00000000), (0x8002F8EC, 0x00822021, 0x00402021),
]


# Memory card title: strcpy from 0x80043A1C (the unused compressor) instead of the 38-byte slot at 0x80012094.
CARD_TITLE = [
    (0x80079A40, 0x3C058001, 0x3C058004),
    (0x80079A44, 0x24A52094, 0x24A53A1C),
]

# Dictionary entry 0 shows the player's name: given name first (D1). 0x800BC4F0 = family, 0x800BC4E8 = given.
_FAMILY, _GIVEN = 0x2484C4F0, 0x2484C4E8  # addiu a0, a0, ...
GIVEN_NAME_FIRST = [
    (0x80054698, _FAMILY, _GIVEN), (0x800546B0, _FAMILY, _GIVEN),  # first name drawn, and its length
    (0x800546E8, _GIVEN, _FAMILY), (0x80054700, _GIVEN, _FAMILY),  # second name, and its length
    (0x80054724, _FAMILY, _GIVEN),  # where the second starts: after the first
]


# Move map: unselected places were drawn at half size (depth 0x400), where English cannot be read. All at 0x200 now;
# the dim colour still marks them.
# The label was nudged 8 pixels right because the Japanese used 64 of its 80; the English is centred in all 80.
MOVEMAP = [(0x8006D9FC, 0x24020400, 0x24020200), (0x8006DB60, 0x24430008, 0x24430000)]


def apply(exe, patches, note=None):
    """`note(offset, bytes, writer)` logs each write (tools/writes.py)."""
    for address, old, new in patches:
        at = address - LOAD
        found, = struct.unpack_from("<I", exe, at)
        require(found == old, f"{address:#x} holds {found:08x}, expected {old:08x}")
        struct.pack_into("<I", exe, at, new)
        if note:
            note(at, struct.pack("<I", new), f"patch {address:#x}")


def sprites(exe, table, note=None):
    """Point the menu sprite records at the English labels that moved or grew on their sheet. `table`: gfx/cells.txt,
    address <tab> sheet <tab> old u,v,w,h[,offset x] <tab> new <tab> note."""
    count = 0
    for line in table.splitlines()[1:]:
        address, _, old, new, _ = line.split("\t")
        at = int(address, 16) - LOAD
        old, new = ([int(v) for v in cell.split(",")] for cell in (old, new))
        # Texture coordinates are bytes: a cell that ends at 256 wraps to 0 and draws the whole sheet backwards.
        require(new[0] + new[2] < 256 and new[1] + new[3] < 256, f"sprite {address} reaches the edge of its sheet")
        for place, was, now in zip((8, 10, 12, 14, 20), old, new, strict=False):
            found, = struct.unpack_from("<h", exe, at + place)
            require(found == was, f"sprite {address}+{place} holds {found}, expected {was}")
            struct.pack_into("<h", exe, at + place, now)
            if note and was != now:
                note(at + place, struct.pack("<h", now), f"sprite {address}+{place}")
        count += 1
    return count


def dictionary(raw, texts):
    """DIC.DAT with wider records. `texts`: {id: encoded text}; other records keep their Japanese."""
    out, pos = bytearray(), 0
    while (key := struct.unpack_from("<i", raw, pos)[0]) != -1:
        text = texts.get(key, bytes(raw[pos+13:pos+143]))
        require(len(text) <= DIC_STRIDE - 14, f"dictionary entry {key} too long")
        out += raw[pos:pos+13] + text.ljust(DIC_STRIDE - 13, b"\0")
        pos += 144
    out += b"\xff\xff\xff\xff"
    return out + bytes(-len(out) % 2048)
