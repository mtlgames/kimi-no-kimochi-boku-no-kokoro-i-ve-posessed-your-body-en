"""Check a built English disc against the original: every change is a planned one, the text on it is the script's,
nothing Japanese is left, and every drawn row fits its measured box.

    python -X utf8 tools/verify.py [BUILD_DIR]     (default build/)
    python -X utf8 tools/verify.py --fresh         build into a temporary folder first (the pre-commit check)

Writes BUILD_DIR/english.tsv, the rows as drawn (boxes.py input)."""
import re
import struct
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import align  # noqa: E402
import build  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import nfp  # noqa: E402
import patches  # noqa: E402
import tim  # noqa: E402
import unpack  # noqa: E402
from skill import SCRIPTS  # noqa: E402
from spc import require, u32  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
JAPANESE = re.compile("[぀-ヺー-ヿ㐀-鿿ｦ-ﾟ]")
LOGGED = ("PROF.DAT", "SCHEDULE.DAT", "STEST.DAT", "FNT15X15.DAT", "KANJI.DAT")  # SYS.NFP members written in place
OLD_TITLE = 0x80012094  # the card title's first home; its bytes stay, nothing may point at them
OLD_TITLE_AT = range(0x2894, 0x28BA)  # its Japanese (hits at 0x2896 and 0x28A2) is dead data: references() proves it
TITLE_REF = 0x80079A40  # lui/addiu that loads the title's address


def exe_ranges(size, entries):
    """Every place in SLPS_022.71 the build may write, as (file offset, length)."""
    spans = [(e.parts[0][0], len(e.parts[0][1])) for e in entries if e.source == extract.EXE]
    words = (patches.DICTIONARY + patches.SCHEDULE + patches.CARD_TITLE + patches.GIVEN_NAME_FIRST + patches.MOVEMAP
             + patches.CHOICE)
    spans += [(address - patches.LOAD, 4) for address, *_ in words]
    for line in (ROOT / "gfx" / "cells.txt").read_text(encoding="utf-8").splitlines()[1:]:
        spans.append((int(line.split("\t")[0], 16) - patches.LOAD + 8, 14))  # a sprite record's cell
    spans += [(0x80043A1C - patches.LOAD, 0x80),  # card title and lyrics stub, in the unused compressor
              (0x80060684 - patches.LOAD, 4), (0x80060C78 - patches.LOAD, 4),  # lyrics hooks
              (0x10, 4), (0x1C, 4),  # header: entry point and size
              (size, 0x10000)]  # the appended lyrics blob
    return spans


def logged(name, old, new, allowed, log, tmp):
    """romdiff.py with the write log: the clean bytes, the written bytes, no overlap, nothing else changed."""
    if not log.is_file():
        return [f"{name}: the build logged no writes"]
    bad = []
    for line in log.read_text(encoding="utf-8").splitlines():
        offset, was = line.split(" ")[:2]
        start, end = int(offset, 16), int(offset, 16) + len(was) // 2
        if not any(a <= start and end <= a + n for a, n in allowed):
            bad.append(f"{name}: a write outside the planned places: {line[:80]}")
    (tmp / "old").write_bytes(old)
    (tmp / "new").write_bytes(new)
    run = subprocess.run(PY + [str(Path(SCRIPTS) / "romdiff.py"), str(tmp / "old"), str(tmp / "new"), "--writes",
                               str(log)], capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        bad.append(f"{name}: {(run.stdout + run.stderr).strip()[-600:]}")
    return bad[:10]


def archive(path_old, path_new):
    """(old members, new members) of one NFP archive, after checking everything around the members."""
    old, new = path_old.read_bytes(), path_new.read_bytes()
    a, b = nfp.entries(old), nfp.entries(new)
    require([n for n, *_ in a] == [n for n, *_ in b], f"{path_new.name}: the member list changed")
    first = a[0][1] * nfp.SECTOR
    head, other = bytearray(old[:first]), bytearray(new[:first])
    for i in range(len(a)):
        at = nfp.SECTOR + 20 * i + 12
        head[at:at + 8] = other[at:at + 8] = bytes(8)
    require(head == other, f"{path_new.name}: the archive header or directory changed")
    end = a[0][1]
    for name, start, size in b:
        require(start == end, f"{path_new.name}: {name} starts at sector {start}, not {end}")
        end = start + size
    require(end * nfp.SECTOR == len(new), f"{path_new.name}: wrong archive size")
    return extract.members(path_old), extract.members(path_new)


def graphics(archive_name, member, old, new, images):
    """The member against the planned redraw; a .PAK file by file."""
    name = f"{archive_name}/{member}"
    if not member.endswith(".PAK"):
        planned = images.get(name, old)
        return [] if new.rstrip(b"\0") == planned.rstrip(b"\0") else [f"{name}: not the planned picture"]
    count, base = struct.unpack_from("<2I", old, 0)
    if new[:16] != old[:16]:
        return [f"{name}: PAK header changed"]
    for i in range(count):
        at = 16 + 16 * i
        kinds = [raw[base + u32(raw, at + 12) + 8:][:8] for raw in (old, new)]
        if new[at:at + 12] != old[at:at + 12] or kinds[0] != kinds[1]:
            return [f"{name}: PAK directory changed"]
    was, now = tim.pak_entries(old), tim.pak_entries(new)
    return [f"{name}/{leaf}: not the planned picture" for leaf in was if now[leaf] != images.get(f"{name}/{leaf}", was[leaf])]


class Rows:
    """The text as drawn, for boxes.py and the Japanese scan."""

    def __init__(self, pairs):
        self.pairs, self.rows, self.seen, self.japanese = pairs, [], Counter(), []

    def text(self, raw):
        return align.decode(raw, self.pairs)[0]

    def add(self, key, group, lines):
        lines = [line.rstrip() for line in lines]
        while len(lines) > 1 and not lines[-1]:
            lines.pop()
        if any(JAPANESE.search(line) for line in lines):
            self.japanese.append(f"{key}: Japanese left: {' '.join(lines)[:60]}")
        # boxes.py counts East Asian wide characters as two cells; every full-width glyph of the font is one
        lines = ["".join(c if ord(c) <= 126 or unicodedata.east_asian_width(c) in "WF" else "〓" for c in line)
                 for line in lines]
        self.seen[key] += 1
        suffix = f"#{self.seen[key]}" if self.seen[key] > 1 else ""
        self.rows.append(f"{key}{suffix}\t{group}\t\t" + r"\n".join(lines))


def same(key, drawn, want, bad):
    if align.norm(drawn) != align.norm(want):
        bad.append(f"{key}: the disc says {drawn!r}, the script {want!r}")


def chunks(data, size, rows):
    data = data.rstrip(b"\0")
    return [rows.text(data[i:i + size]) for i in range(0, len(data), size)]


def scripts(old, new, entries, en, rows):
    """SCR.NFP, module by module."""
    bad, by_source = [], {}
    for e in entries:
        if e.source.endswith(".SPC"):
            by_source.setdefault(e.source, []).append(e)
    secrets = iter(insert.SECRET)
    for name, raw in old.items():
        messages, literals, keys, plain = align.plan(name, by_source.get(name, []), en, secrets)
        try:
            found, _ = align.walk(raw, new[name], messages, literals, rows.pairs)
        except ValueError as error:
            bad.append(f"{name}: {error}")
            continue
        missing = set(messages) - {pc for pc, *_ in found}
        if missing:
            bad.append(f"{name}: translated messages not in the module: {sorted(missing)[:5]}")
        for pc, calls, _ in found:
            e = keys.get(pc)
            if not e:
                continue
            portrait = bool(e.speaker)
            for call in calls:
                lines = [rows.text(r) for r in call]
                if portrait:  # speech leaves the first cell to the icon; narration between speeches has the whole row
                    rows.add(e.key, "portrait", [line[2:] for line in lines if line.startswith("  ")])
                    lines = [line for line in lines if not line.startswith("  ")]
                rows.add(e.key, "message", lines)
        for call in align.spc.calls(new[name]):
            for lit in call.literals:
                if JAPANESE.search(rows.text(lit.raw)) and not any(raw[o:o + len(lit.raw)] == lit.raw for o in plain):
                    bad.append(f"{name}: Japanese literal left: {rows.text(lit.raw)[:40]}")
        after = align.spc.calls(new[name])
        new_literals = [lit for call in after for lit in call.literals]
        for offset, e in keys.items():
            if e.box == "message":
                continue
            hits = [lit for lit in new_literals if align.norm(rows.text(lit.raw)) == align.norm(en[e.key])]
            if hits:
                rows.add(e.key, e.box, [rows.text(hits[0].raw)])
            else:
                bad.append(f"{e.key}: not found in the built module")
    return bad


def organizer(old, new, entries, en, rows, images):
    """SYS.NFP members that are laid out afresh or redrawn. The in-place ones have write logs."""
    bad = []
    wanted = {(e.source, int(e.key.rsplit("_", 1)[1])): e for e in entries if e.source in ("DIC.DAT", "DIARY.DAT")}
    for member, data in old.items():
        if member in LOGGED:
            continue
        if member not in ("DIC.DAT", "DIARY.DAT"):
            bad += graphics("SYS", member, data, new[member], images)

    was, now = old["DIC.DAT"], new["DIC.DAT"]
    p = q = 0
    while u32(was, p) != 0xFFFFFFFF:
        e = wanted[("DIC.DAT", u32(was, p))]
        if now[q:q + 13] != was[p:p + 13] or now[q + patches.DIC_STRIDE - 1]:
            return bad + [f"DIC.DAT: record {e.key} header or end changed"]
        lines = chunks(now[q + 13:q + patches.DIC_STRIDE], 26, rows)
        if e.key in en:
            same(e.key, "".join(lines), en[e.key], bad)
        elif now[q + 13:q + 143] != was[p + 13:p + 143]:
            bad.append(f"{e.key}: changed without English")
        rows.add(e.key, "dictionary", lines)
        p, q = p + 144, q + patches.DIC_STRIDE
    if now[q:q + 4] != b"\xff" * 4 or any(now[q + 4:]):
        bad.append("DIC.DAT: wrong end")

    was, now = old["DIARY.DAT"], new["DIARY.DAT"]
    count = english.DIARY_ENTRIES
    pointers = [u32(now, 4 + 4 * i) for i in range(count + 1)]
    if pointers[0] != english.DIARY_TEXT or pointers != sorted(pointers) or u32(now, 0) != pointers[-1] \
            or now[4 + 4 * (count + 1):english.DIARY_TEXT] != was[4 + 4 * (count + 1):english.DIARY_TEXT]:
        return bad + ["DIARY.DAT: bad pointer table"]
    for i in range(count):
        start, end = pointers[i], pointers[i + 1]
        text = now[start:end - 2]
        e = wanted[("DIARY.DAT", i)]
        if now[end - 2:end] != b"\0\0" or len(text) % english.ROW:
            bad.append(f"{e.key}: wrong entry shape")
        lines = [rows.text(text[j:j + english.ROW]) for j in range(0, len(text), english.ROW)] or [""]
        if e.key in en:
            same(e.key, "".join(lines), en[e.key], bad)
        elif text != was[u32(was, 4 + 4 * i):u32(was, 8 + 4 * i) - 2]:
            bad.append(f"{e.key}: changed without English")
        rows.add(e.key, "diary", lines)
    blank = was[u32(was, 0):u32(was, 0) + english.ROW]
    if now[pointers[-1]:pointers[-1] + english.ROW] != blank or any(now[pointers[-1] + english.ROW:]):
        bad.append("DIARY.DAT: the fallback row or padding changed")

    kanji, desc, pos = new["KANJI.DAT"], 96, 584  # the name keyboard's page table and grids
    for page in range(6):
        first, count = struct.unpack_from("<2I", kanji, page * 16)
        if first != desc:
            return bad + [f"KANJI.DAT: page {page} points to {first}"]
        for _ in range(count):
            start, cells = struct.unpack_from("<2I", kanji, desc)
            if start != pos or pos + 26 * cells > 16132:
                return bad + [f"KANJI.DAT: grid at {desc} points to {start}"]
            if JAPANESE.search(rows.text(kanji[pos:pos + 26 * cells])):
                bad.append("KANJI.DAT: Japanese left in a keyboard grid")
            desc, pos = desc + 8, pos + 26 * cells
    if kanji[desc:desc + 8] != b"\xff" * 8 or any(kanji[pos:16132]):
        bad.append("KANJI.DAT: wrong end")
    return bad


def fields(sys_new, exe, entries, en, rows):
    """Fixed-size fields of SYS.NFP and the EXE."""
    bad = []
    hi, lo = u32(exe, TITLE_REF - patches.LOAD), u32(exe, TITLE_REF + 4 - patches.LOAD)
    title = ((hi & 0xFFFF) << 16) + struct.unpack("<h", struct.pack("<H", lo & 0xFFFF))[0]
    for e in entries:
        if e.data or e.source in ("DIC.DAT", "DIARY.DAT") or e.source.endswith(".SPC"):
            continue
        offset, size = e.parts[0][0], len(e.parts[0][1])
        raw = exe if e.source == extract.EXE else sys_new[e.source]
        group = e.box
        if group == "schedule":
            lines = [rows.text(raw[offset:offset + 24].rstrip(b"\0"))]
        elif group == "sound_test":
            lines = [rows.text(raw[offset:offset + 29].rstrip(b" \0"))]
        elif group == "profile":
            lines = [rows.text(raw[offset + i:offset + i + 36]) for i in range(0, size, 36)]
        elif group == "card_title":
            at = title - patches.LOAD
            lines = [rows.text(exe[at:exe.index(0, at)])]
        else:
            lines = [rows.text(raw[offset:offset + size])]
        if e.key in en:
            want = en[e.key]
            same(e.key, "".join(lines), want, bad)
        if e.key in english.NAME_ENTRY:
            text, lines = lines[0], []
            for width in english.NAME_ENTRY[e.key]:
                lines.append(text[:width])
                text = text[width:]
            group = {"EXE_2014": "name_confirm", "EXE_2038": "name_blank", "EXE_2044": "name_tabs"}[e.key]
        elif e.key in english.YES_NO:
            group = "card_confirm"
        rows.add(e.key, group, lines)
    return bad


def references(exe):
    """Nothing still points at the old card title."""
    words = [u32(exe, i) for i in range(0x800, len(exe) - 3, 4)]
    hits = [i for i, w in enumerate(words) if w == OLD_TITLE]
    for i, w in enumerate(words):
        if w >> 26 == 0x0F and w & 0xFFFF == OLD_TITLE >> 16:  # lui reg, 0x8001
            reg = w >> 16 & 31
            hits += [i for x in words[i + 1:i + 8]
                     if x >> 26 in (0x09, 0x0D) and x >> 21 & 31 == reg and x & 0xFFFF == OLD_TITLE & 0xFFFF]
    return [f"SLPS_022.71+{0x800 + 4 * i:#x}: still refers to the old card title" for i in hits]


def exe_japanese(exe, size, entries, pairs):
    """NUL-terminated Japanese strings anywhere in the EXE that are neither English pairs nor protected data."""
    protected = [(e.parts[0][0], len(e.parts[0][1])) for e in entries if e.source == extract.EXE and e.data]
    bad = []
    pattern = rb"(?<=\0)(?:[\x81-\x9f\xe0-\xea][\x40-\xfc]|[\x20-\x7e]){2,}(?=\0)"
    for m in re.finditer(pattern, exe[:size]):
        text = align.decode(m[0], pairs)[0]
        try:
            m[0].decode("cp932")
        except UnicodeDecodeError:
            continue
        if not re.search("[぀-ヿ]{2}|[一-鿿]{2}", text):
            continue
        if any(a <= m.start() < a + n for a, n in protected) or m.start() in OLD_TITLE_AT:
            continue
        bad.append(f"SLPS_022.71+{m.start():#x}: Japanese left: {text[:40]}")
    return bad


def verify(out, tmp):
    """Problems of the disc in `out` against the original."""
    trees = []
    for side, cue in (("jp", next((ROOT / "rom").glob("*.cue"))), ("en", out / build.CUE)):
        unpack.extract(cue, tmp / side)
        trees.append(tmp / side / "tree")
    old, new = trees
    names = [sorted(p.relative_to(t).as_posix() for p in t.rglob("*") if p.is_file()) for t in trees]
    if names[0] != names[1]:
        return ["the file list changed"]
    entries = list(extract.entries(old))
    en = english.translations()
    images = gfx.redrawn(gfx.Source(old))
    archives = {"SCR", "SYS"} | {image.split("/")[0] for image in images}
    bad = []
    audio = ROOT / "rom" / build.check_rom.check()[1].name
    if audio.read_bytes() != (out / build.AUDIO).read_bytes():
        bad.append("the audio track changed")
    for name in names[0]:
        if name != extract.EXE and name.removesuffix(".NFP") not in archives \
                and (old / name).read_bytes() != (new / name).read_bytes():
            bad.append(f"{name}: changed, and nothing should write it")

    members = {name: archive(old / f"{name}.NFP", new / f"{name}.NFP") for name in sorted(archives)}
    rows = Rows(align.font_pairs(members["SYS"][1]["FNT15X15.DAT"]))
    for name, (a, b) in members.items():
        if name not in ("SCR", "SYS"):
            for member, data in a.items():
                bad += graphics(name, member, data, b[member], images)
    bad += scripts(*members["SCR"], entries, en, rows)

    was, now = members["SYS"]
    for member in LOGGED:
        spans = [(e.parts[0][0], max(len(e.parts[0][1]), {"schedule": 24, "sound_test": 29}.get(e.box, 0)))
                 for e in entries if e.source == member]
        if member in ("FNT15X15.DAT", "KANJI.DAT"):
            spans = [(0, len(was[member]))]
        bad += logged(f"SYS.NFP/{member}", was[member], now[member], spans, out / "writes" / f"{member}.txt", tmp)
    bad += organizer(was, now, entries, en, rows, images)

    exe_old, exe = (old / extract.EXE).read_bytes(), (new / extract.EXE).read_bytes()
    bad += logged(extract.EXE, exe_old, exe, exe_ranges(len(exe_old), entries),
                  out / "writes" / f"{extract.EXE}.txt", tmp)
    bad += fields(now, exe, entries, en, rows)
    bad += references(exe)
    bad += exe_japanese(exe, len(exe_old), entries, rows.pairs)
    bad += rows.japanese

    (out / "english.tsv").write_text("\n".join(rows.rows) + "\n", encoding="utf-8", newline="\n")
    run = subprocess.run(PY + [str(Path(SCRIPTS) / "boxes.py"), str(out / "english.tsv"), "docs/boxes.tsv"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        bad.append((run.stdout + run.stderr).strip()[-1500:])
    return bad


def main(argv):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if argv == ["--fresh"]:
            out = tmp / "build"
            build.build(out, english=True)
        else:
            out = Path(argv[0]).resolve() if argv else build.BUILD
        bad = verify(out, tmp)
    for problem in bad[:60]:
        print(problem)
    print(f"verify: {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
