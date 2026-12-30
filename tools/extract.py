"""Extract the verified Japanese disc to script/ (or a new directory via --out).

No translation is overwritten. Each TSV row records every component's original
file offset, including the individual VM literals of a multi-line message.
"""
import argparse
import re
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import check_rom
import nfp
import spc
import unpack
from spc import require, u32
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
EXE = "SLPS_022.71"
LINE = "{line}"  # VM argument boundary, not a byte in the disc
HEADER = ("id", "box", "speaker", "jp", "en", "source", "offsets")
DATA_HEADER = ("id", "kind", "speaker", "original", "source", "offsets")


def glyphs():
    """ASCII and the two-byte repertoire of the game's fonts, including NEC symbols."""
    yield r"20=\s"
    for i in range(33, 127):
        yield f"{i:02X}={chr(i)}"
    for lead in (*range(0x81, 0xA0), *range(0xE0, 0xEB)):
        for trail in range(0x40, 0xFD):
            raw = bytes((lead, trail))
            try:
                char = raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            yield f"{raw.hex()}={char}"


JP = Table(glyphs())
DIALOGUE = Table([*glyphs(), *(ROOT / "tbl/dialogue.tbl").read_text(encoding="utf-8").splitlines()])


@dataclass(frozen=True)
class Entry:
    source: str
    key: str
    box: str
    parts: tuple[tuple[int, bytes], ...]
    data: bool = False
    speaker: str = ""

    @property
    def file(self):
        if self.data:
            return "data.tsv"
        return "scenario.tsv" if self.source.endswith(".SPC") else "system.tsv"

    @property
    def codec(self):
        return DIALOGUE if self.box == "message" else JP

    def fields(self):
        strings = []
        for offset, raw in self.parts:
            text, used = self.codec.decode(raw, length=len(raw))
            require(used == len(raw) and self.codec.encode(text) == raw,
                    f"{self.source}+{offset:#x}: failed roundtrip")
            strings.append(text)
        fields = [self.key, self.box, self.speaker, LINE.join(strings)]
        if not self.data:
            fields.append("")
        fields.extend((self.source, ",".join(f"{off:X}" for off, _ in self.parts)))
        require(all(not re.search(r"[\t\r\n]", f) for f in fields), f"bad TSV field in {self.key}")
        return fields


def scenario(name, raw):
    base = name[:-4]
    for call in spc.calls(raw):
        direct = []
        for lit in call.literals:
            if lit.pushed:
                direct.append(lit)
                continue
            # STRCAT/assignment literals can precede an unrelated syscall.
            if lit.raw.isascii() or lit.raw == b"\x81\xa5":
                kind = "control" if lit.raw.startswith((b"@", b"\x81\xa5")) else "resource"
            elif base in ("S_000001", "S_000003"):
                kind = "default_name"
            elif base == "_MAP_SYS":
                kind = "counter"
            else:
                kind = "quiz"
            yield Entry(name, f"{base}_x{lit.offset:04X}", kind,
                        ((spc.CODE + lit.offset, lit.raw),), kind in ("resource", "control"))

        if not direct:
            continue
        fn = call.function
        if fn == "message":
            parts = tuple((spc.CODE + t.offset, t.raw) for t in direct)
            control_only = all(re.fullmatch(rb"(?:@[Vv]._.{8}|@D_.{4}|\x81[\x40\xa5\x9c])+", t.raw)
                               for t in direct)
            faces = [t.raw.decode("ascii") for t in direct if t.raw.startswith((b"@f_", b"@F_"))]
            key = f"{base}_{call.viewer_id:04d}" if call.viewer_id is not None else f"{base}_v{call.pc:X}"
            yield Entry(name, key, "control" if control_only else fn, parts, control_only, ",".join(faces))
        else:
            for lit in direct:
                data = fn not in ("messselect", "messselect2", "fukidashi")
                require(not data or fn == "strcmp" or lit.raw.isascii(), f"check {name} {fn}")
                yield Entry(name, f"{base}_s{lit.offset:04X}", fn,
                            ((spc.CODE + lit.offset, lit.raw),), data)


def single(name, index, kind, raw, start, end, data=False):
    require(0 <= start < end <= len(raw) and 0 not in raw[start:end],
            f"{name}: invalid field {start:#x}..{end:#x}")
    return Entry(name, f"{name.split('.')[0]}_{index:04d}", kind, ((start, raw[start:end]),), data)


def organizer(files):
    name = "DIC.DAT"
    raw = files[name]
    require(u32(raw, 0xCDE0) == 0xFFFFFFFF and not any(raw[0xCDE4:]), name)
    for p in range(0, 0xCDE0, 144):
        require(raw[p+12] == raw[p+143] == 0, name)
        yield single(name, u32(raw, p), "dictionary", raw, p+13, p+143)

    name = "DIARY.DAT"
    raw = files[name]
    # Last pointer equals the header's end offset and addresses a blank fallback row.
    require(u32(raw, 4) == 0x70C and u32(raw, 1800) == u32(raw, 0) == 0xD546, name)
    for i in range(450):
        start = u32(raw, 4 + i*4)
        end = u32(raw, 8 + i*4) - 2 if i < 449 else 0xD560
        require(raw[end:end+2] == bytes(2) and (end - start) % 26 == 0, name)
        yield single(name, i, "diary", raw, start, end, i == 449)
    require(not any(raw[0xD560:]), name)

    name = "PROF.DAT"
    raw = files[name]
    require(u32(raw, 0) == 0x108 and not any(raw[0x4200:]), name)
    for i in range(66):
        start = u32(raw, i*4)
        end = u32(raw, i*4+4) if i < 65 else 0x4200
        require(end - start == 252, name)
        yield single(name, i, "profile", raw, start, end)

    name = "SCHEDULE.DAT"
    raw = files[name]
    require((u32(raw, 0), u32(raw, 4), u32(raw, 0x488)) == (8, 0x488, 0xFFFFFFFF)
            and not any(raw[0x48C:]), name)
    for p in range(8, 0x488, 32):
        require(not any(raw[p+24:p+32]), name)
        yield single(name, u32(raw, p), "schedule", raw, p+8, p+24)

    name = "STEST.DAT"
    raw = files[name]
    require(u32(raw, 0) == 110 and raw[4844] == 255 and not any(raw[4845:]), name)
    for i in range(110):
        start = 4 + i*44 + 9
        end = raw.index(0, start, start+29)
        require(not raw[end+1:start+29].strip(b" "), name)
        yield single(name, i, "sound_test", raw, start, end)

    # The keyboard grids need a layout change, not a prose translation.
    name = "KANJI.DAT"
    raw = files[name]
    desc = 96
    start = 584
    for page in range(6):
        require(u32(raw, page*16) == desc, name)
        for _ in range(u32(raw, page*16+4)):
            require(u32(raw, desc) == start, name)
            end = start + 26 * u32(raw, desc+4)
            yield single(name, (desc-96)//8, "keyboard", raw, start, end, True)
            desc += 8
            start = end
    require(desc == 576 and raw[576:584] == b"\xff"*8 and start == 16132 and not any(raw[start:]), name)


def executable(raw):
    refs = defaultdict(list)
    for kind, table, count, first, end in (
        ("name_entry", 0xA34E4, 5, 0x2014, 0x20A0),
        ("save_slot", 0xA3558, 6, 0x22EC, 0x23C4),
        ("memory_card", 0xA3C90, 52, 0x291C, 0x2DC0),
    ):
        for site in range(table, table+count*4, 4):
            target = u32(raw, site) - 0x8000F800
            require(first <= target < end, f"bad {kind} pointer at {site:#x}")
            refs[target].append(site)
        pos = first
        while pos < end:
            stop = raw.index(0, pos, end)
            require(pos in refs and (kind == "name_entry" or stop-pos == 32), f"bad slot {pos:#x}")
            yield Entry(EXE, f"EXE_{pos:04X}", kind, ((pos, raw[pos:stop]),), pos == 0x2B80)
            del refs[pos]
            pos = (stop + 4) & ~3
            require(not any(raw[stop:pos]), f"bad padding at {stop:#x}")
        require(pos == end and not refs, f"interior pointer in {kind}: {refs}")

    require(raw[0x6A240:0x6A248] == bytes.fromhex("0180053c9420a524"), "card title address")
    require(raw.index(0, 0x2894) == 0x28BA, "card title size")
    yield Entry(EXE, "EXE_2894", "card_title", ((0x2894, raw[0x2894:0x28BA]),))

    for first, end, kind in (
        (0xC24, 0xCF0, "glyph_map"), (0x1FD0, 0x1FEC, "blank"), (0x20BC, 0x20D0, "blank"),
        (0x19C4, 0x19F4, "menu_id"), (0xACFD8, 0xACFE0, "menu_id"),
        (0x27C0, 0x2820, "menu_id"), (0xAD31C, 0xAD3EC, "menu_id"),
    ):
        pos = first
        while pos < end:
            stop = raw.index(0, pos, end)
            yield Entry(EXE, f"EXE_{pos:04X}", kind, ((pos, raw[pos:stop]),), True)
            pos = (stop + 4) & ~3


def members(path):
    raw = path.read_bytes()
    return {n: raw[p*nfp.SECTOR:(p+size)*nfp.SECTOR] for n, p, size in nfp.entries(raw)}


def entries(tree):
    scripts = members(tree / "SCR.NFP")
    require(len(scripts) == 256, "incomplete script directory")
    for name, raw in scripts.items():
        require(name.endswith(".SPC"), name)
        yield from scenario(name, raw)
    yield from organizer(members(tree / "SYS.NFP"))
    yield from executable((tree / EXE).read_bytes())


def headers():
    return {"scenario.tsv": HEADER, "system.tsv": HEADER, "data.tsv": DATA_HEADER}


def write(tree, out):
    lines = {name: ["\t".join(cols)] for name, cols in headers().items()}
    ids = set()
    counts = Counter()
    for entry in entries(tree):
        require(entry.key not in ids, f"duplicate ID {entry.key}")
        ids.add(entry.key)
        lines[entry.file].append("\t".join(entry.fields()))
        counts[entry.box] += len(entry.parts)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in lines.items():
        with (out / name).open("x", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rows) + "\n")
        print(f"{name}: {len(rows)-1} rows")
    print(f"{counts.total()} fields:", dict(sorted(counts.items())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "script")
    args = parser.parse_args()
    if any((args.out / name).exists() for name in headers()):
        parser.error("output already exists, use --out with a fresh directory")
    check_rom.check()
    with tempfile.TemporaryDirectory() as tmp:
        unpack.extract(next((ROOT / "rom").glob("*.cue")), Path(tmp))
        write(Path(tmp) / "tree", args.out)


if __name__ == "__main__":
    main()
