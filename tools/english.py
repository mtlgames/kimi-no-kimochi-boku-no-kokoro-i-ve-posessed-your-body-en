"""Write the English of script/*.tsv and the redrawn images of gfx/ into an unpacked, hash-verified disc tree."""
import struct
import unicodedata
from collections import defaultdict
from pathlib import Path

import extract
import gfx
import lyrics
import patches
import scenes
import spc
import textform
from insert import SECRET, archive, keyboard, wide
from latin import SPACE, Font
from spc import require
from writes import Writes

ROOT = Path(__file__).resolve().parents[1]
# EXE slots whose box draws a YES / NO cursor: the answers stay where the original had them.
YES_NO = {"EXE_22EC", "EXE_2B14", "EXE_2CA0"}
NAME_ENTRY = {"EXE_2014": [6, 6, 4, 16], "EXE_2038": [8], "EXE_2044": [4, 4, 8, 8, 8, 8]}
DIARY_TEXT, DIARY_ENTRIES, ROW = 0x70C, 449, 26
CARD_TITLE = 0x80043A1C  # in the unused compressor (docs/re/exe.md)


def translations():
    """{id: English} of every translated row."""
    out = {}
    for name in ("scenario.tsv", "system.tsv"):
        lines = (ROOT / "script" / name).read_text(encoding="utf-8").splitlines()
        header = lines[0].split("\t")
        for line in lines[1:]:
            row = dict(zip(header, line.split("\t"), strict=True))
            if row["en"]:
                out[row["id"]] = row["en"]
    return out


def fill(data, size, key):
    """`data` padded with blank cells to exactly `size` bytes."""
    while len(data) > size and data.endswith(SPACE):
        data = data[:-2]
    require(len(data) <= size and (size - len(data)) % 2 == 0, f"{key}: {len(data)} bytes for {size}")
    return data + SPACE * ((size - len(data)) // 2)


def table_rows(entry, text, font, count):
    """The fixed rows of a dictionary record or a profile."""
    width = textform.BOXES[entry.box][0]
    rows = textform.rows(entry.box, False, text)
    require(len(rows) <= count, f"{entry.key}: {len(rows)} rows, the box holds {count}")
    return b"".join(fill(scenes.encode_row(row, font), width, entry.key) for row in rows + [""] * (count - len(rows)))


def slot(entry, text, font):
    """The strings of one fixed EXE slot, at the original's byte size."""
    size = len(entry.parts[0][1])
    if entry.key in YES_NO:
        question = text.removesuffix("YES / NO").strip()
        text = question.ljust(18) + " YES  /   NO  "  # each within 4 px of the middle of its highlight
    if entry.key in NAME_ENTRY:
        labels = text.split("{line}")
        widths = NAME_ENTRY[entry.key]
        require(len(labels) == len(widths) and all(len(a) <= b for a, b in zip(labels, widths)), f"{entry.key}: {text}")
        text = "".join(a.ljust(b) for a, b in zip(labels, widths))
    require(len(text) <= size, f"{entry.key}: {len(text)} characters for {size}")
    return fill(font.encode(text.ljust(size)), size, entry.key)


def diary(raw, texts):
    """DIARY.DAT with entries of any number of rows: the pointer table is written again."""
    out = bytearray(raw[:DIARY_TEXT])
    for i in range(DIARY_ENTRIES):
        start, end = struct.unpack_from("<2I", raw, 4 + 4 * i)
        struct.pack_into("<I", out, 4 + 4 * i, len(out))
        out += texts.get(i, raw[start:end - 2]) + b"\0\0"
    blank, = struct.unpack_from("<I", raw, 0)
    struct.pack_into("<I", out, 4 + 4 * DIARY_ENTRIES, len(out))
    struct.pack_into("<I", out, 0, len(out))
    out += raw[blank:blank + ROW]
    return out + bytes(-len(out) % 2048)


def card_title(exe, text, log):
    """The memory card shows it in the BIOS font: full-width, and longer than the old slot."""
    data = wide(text)
    require(len(data) <= 62, f"card title: {len(data) // 2} characters, the card holds 31")
    log.put(extract.EXE, exe, CARD_TITLE - patches.LOAD, data.ljust(64, b"\0"), "card title")
    patches.apply(exe, patches.CARD_TITLE, exe_note(log))


def exe_note(log):
    return lambda offset, data, writer: log.note(extract.EXE, offset, data, writer)


def graphics(tree, system, exe, log):
    """The redrawn images, into SYS.NFP (already open) and the other archives."""
    problems = []
    images = gfx.redrawn(gfx.Source(tree), problems=problems)
    require(not problems, "\n".join(problems))
    names = sorted({image.split("/")[0] for image in images})
    opened = {name: system if name == "SYS" else extract.members(tree / f"{name}.NFP") for name in names}
    for name, members in opened.items():
        gfx.replace(members, name, images)
    cells = patches.sprites(exe, (ROOT / "gfx" / "cells.txt").read_text(encoding="utf-8"), exe_note(log))
    grown = sum(archive(tree / f"{name}.NFP", members) for name, members in opened.items() if name != "SYS")
    print(f"{len(images)} images, {cells} sprite records")
    return grown


def insert(tree, output):
    """Returns how many sectors the disc grew. In-place writes are logged under output/writes/."""
    en = translations()
    entries = list(extract.entries(tree))  # before the tree changes
    scripts = extract.members(tree / "SCR.NFP")
    system = {k: bytearray(v) for k, v in extract.members(tree / "SYS.NFP").items()}
    exe = bytearray((tree / extract.EXE).read_bytes())
    log = Writes({**system, extract.EXE: exe})
    font = Font(system["FNT15X15.DAT"], lambda offset, data, writer: log.note("FNT15X15.DAT", offset, data, writer))
    keyboard(system["KANJI.DAT"], font)
    log.note("KANJI.DAT", 0, system["KANJI.DAT"], "name keyboard")
    blocks, edits = defaultdict(dict), defaultdict(dict)
    dic, days, secrets, done = {}, {}, 0, set()
    spans = {name: scenes.message_spans(raw) for name, raw in scripts.items()}
    for entry in entries:
        if entry.data:
            if entry.box == "strcmp" and entry.source == "S_000003.SPC" and secrets < len(SECRET):
                edits[entry.source][entry.parts[0][0]] = wide(SECRET[secrets])
                secrets += 1
            continue
        if entry.key not in en:
            continue
        text, box = en[entry.key], entry.box
        offset, original = entry.parts[0]
        number = int(entry.key.rsplit("_", 1)[1]) if entry.source.endswith(".DAT") else None
        first = offset - spc.CODE - 3
        data = None  # replaces the bytes at `offset` of a SYS.NFP file or the EXE
        if box == "message":
            if first not in spans.get(entry.source, ()):
                continue
            blocks[entry.source][first] = (entry.fields()[3], text, bool(entry.speaker))
        elif box in ("messselect", "messselect2", "quiz"):
            edits[entry.source][offset] = scenes.encode_row(text, font)
        elif box == "fukidashi":
            require(len(text) <= 8 and text.isascii(), f"{entry.key}: {text}")
            edits[entry.source][offset] = text.encode("ascii")
        elif box == "default_name":
            edits[entry.source][offset] = font.encode(text)
        elif box == "counter":
            require(wide(text) == original, f"{entry.key}: the digits stay as they are")
        elif box == "dictionary":
            dic[number] = table_rows(entry, text, font, 6)
        elif box == "diary":
            days[number] = b"".join(fill(scenes.encode_row(r, font), ROW, entry.key)
                                    for r in textform.rows("diary", False, text))
        elif box == "profile":
            data = table_rows(entry, text, font, 7)
        elif box == "schedule":
            require(len(text) <= 20, f"{entry.key}: {text}")
            # 20 characters and a NUL in the record's 24 bytes
            log.put(entry.source, system[entry.source], offset,
                    font.encode(text.ljust(20)).ljust(24, b"\0"), entry.key)
        elif box == "sound_test":
            raw = unicodedata.normalize("NFKC", text).encode("ascii")
            require(len(raw) <= 28, f"{entry.key}: {text}")
            log.put(entry.source, system[entry.source], offset, (raw + b"\0").ljust(29, b" "), entry.key)
        elif box in ("name_entry", "save_slot", "memory_card"):
            # The full-width underlines of the name cells stay: half-width ones cut through the letters.
            data = original if text == entry.fields()[3] else slot(entry, text, font)
        elif box == "card_title":
            card_title(exe, text, log)
        else:
            raise ValueError(f"{entry.key}: no inserter for {box}")
        if data is not None:
            require(len(data) == len(original), f"{entry.key}: size changed")
            target = exe if entry.source == extract.EXE else system[entry.source]
            log.put(entry.source, target, offset, data, entry.key)
        done.add(entry.key)
    require(secrets == len(SECRET), "the secret name keys moved")
    left = sorted({e.key for e in entries if not e.data and e.key in en} - done)
    require(not left, f"{len(left)} translated rows not inserted: {left[:20]}")
    for name, raw in scripts.items():
        most = scenes.FEWER_ROWS.get(name, scenes.BOX_ROWS)
        scripts[name] = scenes.rewrite(raw, edits[name], scenes.paginate(raw, blocks[name], font, most))
    patches.apply(exe, patches.DICTIONARY + patches.SCHEDULE + patches.GIVEN_NAME_FIRST + patches.MOVEMAP + patches.CHOICE,
                  exe_note(log))
    system["DIC.DAT"] = patches.dictionary(system["DIC.DAT"], dic)
    system["DIARY.DAT"] = diary(system["DIARY.DAT"], days)
    grown = graphics(tree, system, exe, log)
    new = lyrics.install(exe, exe_note(log))
    log.save(output / "writes")
    grown += (len(new) - len(exe)) // 2048
    (tree / extract.EXE).write_bytes(new)
    grown += archive(tree / "SCR.NFP", scripts) + archive(tree / "SYS.NFP", system)
    print(f"{len(done)} rows in English, {len(font.codes)} pairs, {grown} sectors added")
    return grown
