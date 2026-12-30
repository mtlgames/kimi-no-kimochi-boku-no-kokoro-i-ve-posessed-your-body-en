"""List the menu sprites in the executable (docs/re/graphics.md, "Sprite records").

    python -X utf8 tools/sprites.py SHEET.TIM ..     records that draw from that sheet's VRAM page

A record is 15 halfwords: texture page x, y; palette x, y; u, v, w, h; screen x, y; offset x, y; flags; 0; priority."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract  # noqa: E402
import gfx  # noqa: E402

SIZE = 30
FROM, TO = 0x800AE000, 0x800B4000


def offset(address):
    return address - 0x80010000 + 0x800


def records(exe):
    """[(address, 15 halfwords)] of everything in the sprite area that looks like a record."""
    out, address = [], FROM
    while address < TO:
        r = struct.unpack_from("<15h", exe, offset(address))
        good = (r[0] % 64 == 0 and 320 <= r[0] < 1024 and r[1] in (0, 256) and 0 <= r[2] < 1024 and r[2] % 16 == 0
                and 0 <= r[3] < 512 and 0 <= r[4] < 256 and 0 <= r[5] < 256 and 0 < r[6] <= 256 and 0 < r[7] <= 256)
        if good:
            out.append((address, r))
            address += SIZE
        else:
            address += 2
    return out


def main(names):
    source = gfx.Source(gfx.ROOT / "work" / "disc" / "tree")
    found = records((source.tree / extract.EXE).read_bytes())
    for name in names:
        t = source.tim(name)
        w = t.pixels.shape[1] * t.depth // 16
        print(f"{name}: VRAM {t.x},{t.y} {w}x{t.pixels.shape[0]}")
        for address, r in found:
            left, top = r[0] + r[4] * t.depth // 16, r[1] + r[5]
            if t.x <= left < t.x + w and t.y <= top < t.y + t.pixels.shape[0]:
                u, v = (left - t.x) * 16 // t.depth, top - t.y
                print(f"  {address:08X} {u:3d},{v:3d} {r[6]:3d}x{r[7]:<3d} at {r[8]},{r[9]} +{r[10]},{r[11]} clut {r[2]},{r[3]}")


if __name__ == "__main__":
    main(sys.argv[1:])
