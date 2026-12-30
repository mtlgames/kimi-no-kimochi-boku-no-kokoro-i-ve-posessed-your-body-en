"""NFP4.0 archives (*.NFP): list entries.

    python -X utf8 tools/nfp.py work/disc/tree/SCR.NFP [--summary]

Format (docs/re/disc.md): sector 0 = magic, u32le entry count at 0x20, u32le first data sector at 0x24; from sector 1,
20-byte entries: name[12], u32be start sector, u32be sector count."""
import struct
import sys
from collections import Counter
from pathlib import Path

SECTOR = 2048
MAGIC = b"NFP4.0 (c)NOBODY"


def entries(data):
    """[(name, start sector, sector count)] in directory order."""
    if data[:16] != MAGIC:
        raise ValueError("not an NFP4.0 archive")
    count, _first = struct.unpack_from("<2I", data, 0x20)
    out = []
    for i in range(count):
        name, start, size = struct.unpack_from(">12s2I", data, SECTOR + 20 * i)
        out.append((name.rstrip(b"\0").decode("ascii"), start, size))
    return out


def main(path, summary):
    data = Path(path).read_bytes()
    ents = entries(data)
    end = struct.unpack_from("<I", data, 0x24)[0]
    gaps = 0
    for name, start, size in ents:
        gaps += start != end
        end = start + size
        if not summary:
            print(f"{start:6d} {size:5d} {name}")
    print(f"{Path(path).name}: {len(ents)} entries, {gaps} gaps, ends at sector {end} of {len(data) / SECTOR:g};",
          dict(Counter(n.rsplit(".", 1)[-1] for n, _, _ in ents)))


if __name__ == "__main__":
    main(sys.argv[1], "--summary" in sys.argv)
