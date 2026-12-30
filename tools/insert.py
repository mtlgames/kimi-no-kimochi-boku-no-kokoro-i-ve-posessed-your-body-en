"""Apply the marker pass to an unpacked, hash-verified disc."""
import re
import string
import struct
import unicodedata
from collections import defaultdict

import extract
import nfp
import spc
from latin import Font
from spc import require

CONTROL = re.compile(r"(@(?:[Vv]._.{8}|[Ff]_\w{2,3}|D_\w{4}|P_\d{2})|\{page\}|\{wait\})")
WAITS = {"{wait}": b"\x81\x9c", "{page}": b"\x81\xa5"}
ALNUM = string.digits + string.ascii_uppercase
TORTURE = "".join(map(chr, range(32, 127))) + "  END"
SECRET = "NOB KO Maki Shu Fuji Yosi Matu Mika Shin Masu Kuwa Tosi Mae Yuki Kato Masa Oga Yuu Shin Sige Hibi Siro Sec Age End eND END end".split()


def token(i):
    require(0 < i < 36**3, "marker id outside three digits")
    return "".join(ALNUM[i // p % 36] for p in (1296, 36, 1))


def sample(tag, width):
    return (f"[{tag}] The quick brown fox jumps over the lazy dog."[:width-1] + "W")


def wide(s):
    return "".join(chr(ord(c)+0xfee0) if c != " " else "　" for c in s).encode("cp932")


def archive(path, members):
    old = path.read_bytes()
    entries = nfp.entries(old)
    new = bytearray(old[:entries[0][1]*2048])
    for i, (name, _, _) in enumerate(entries):
        raw = members[name]
        sectors = (len(raw)+2047)//2048
        struct.pack_into(">II", new, 2048+20*i+12, len(new)//2048, sectors)
        new += raw.ljust(sectors*2048, b"\0")
    path.write_bytes(new)
    return (len(new)-len(old))//2048


def keyboard(raw, font):
    # Present six simple tabs. The two digraph tabs have 26 blocks of two rows.
    upper, lower = string.ascii_uppercase, string.ascii_lowercase
    digits = "1234567890"
    alpha = upper + lower + digits.center(13) + " .,-!?&/+:;  "
    signs = " !?#$%&()*+,-./:;<=>@[\\]^_{|}~"
    grids = [[alpha], [lower + upper + alpha[52:]],
             [[a+b for b in lower] for a in upper],
             [[a+b for b in lower] for a in lower],
             [digits.center(13)+alpha[:52]], [signs]]
    desc, pos = 96, 584
    raw[96:] = bytes(len(raw)-96)
    for page, grid in enumerate(grids):
        struct.pack_into("<4I", raw, page*16, desc, len(grid), 65537 if len(grid)>1 else 0, 0)
        for cells in grid:
            if isinstance(cells, str):
                data = wide(cells.ljust(117))
            else:
                data = b"".join(font.cell(pair) for pair in cells)
            struct.pack_into("<II", raw, desc, pos, len(data)//26)
            raw[pos:pos+len(data)] = data
            pos += len(data)
            desc += 8
    raw[desc:desc+8] = b"\xff"*8
    require(desc <= 576 and pos <= 16132, "keyboard overflow")


def message(entry, tag, font):
    parts, lines = [], []
    portrait = bool(entry.speaker)
    width = 32 if portrait else 34
    group = "portrait" if portrait else "message"
    for _, original in entry.parts:
        text = entry.codec.decode(original, length=len(original))[0]
        buf = bytearray()
        line = ""
        segments = CONTROL.split(text)
        runs = sum(bool(s.strip()) and not CONTROL.fullmatch(s) for s in segments)
        cursor = 0
        for part in segments:
            if not part:
                continue
            if part in WAITS:
                buf += WAITS[part]
            elif part.startswith("@"):
                buf += part.encode("ascii")
            elif part.strip():
                if not line:
                    line = sample(tag, width)
                    if entry.key == "A0002014_0000" and 1 <= len(lines) <= 3:
                        start = (len(lines)-1)*34
                        line = TORTURE[start:start+34]
                    if portrait:
                        buf += b"\x81\x40"
                # Spread the marker across the color runs so dictionary
                # highlights still cover ink rather than an empty substring.
                runs -= 1
                end = cursor+2 if runs else len(line)
                buf += font.encode(line[cursor:end])
                cursor = end
            elif not runs and not line:
                buf += b"\x81\x40"
        if line:
            lines.append(line)
        parts.append(bytes(buf))
    require(lines, entry.key)
    return group, lines, parts


def fixed(entry, tag, font):
    group = entry.box
    _, orig = entry.parts[0]
    size = len(orig)
    if group in ("sound_test", "fukidashi"):
        width = 26 if group == "sound_test" else 8
        line = sample(tag, width).upper()
        if group == "sound_test":
            line = "(" + tag + ")" + line[5:]
        return group, [line], [line.encode("ascii")]
    if group == "card_title":
        line = sample(tag, 19)
        return group, [line], [wide(line)]
    if group == "default_name":
        line = {"天童": "Tendo", "憑太": "Ryuta"}[orig.decode("cp932")]
        return group, [line], [font.encode(line)]
    if group == "counter":
        line = unicodedata.normalize("NFKC", orig.decode("cp932"))
        return group, [line], [wide(line)]
    if group == "name_entry":
        texts = {
            "EXE_2014": ["ＯＫ？", "ＹＥＳ", "ＮＯ", sample(tag, 16)],
            "EXE_2038": ["________"],
            "EXE_2044": ["!?+-", "0 9 ", "ABC     ", "abc     ", "Aa-Zz   ", "aa-zz   "],
        }
        lines = texts.get(entry.key, [sample(tag, size)])
        group = {"EXE_2014": "name_confirm", "EXE_2038": "name_blank",
                 "EXE_2044": "name_tabs"}.get(entry.key, group)
    elif entry.key in ("EXE_22EC", "EXE_2B14", "EXE_2CA0"):
        lines = [sample(tag, 18) + " YES  /  NO   "]
        group = "card_confirm"
    else:
        width = {"profile": 36, "dictionary": 26, "diary": 26, "messselect": 34,
                 "messselect2": 34, "quiz": 34}.get(group, size)
        count = size//width if group in ("profile", "dictionary", "diary") else 1
        lines = [sample(tag, width) for _ in range(count)]
    data = b"".join(font.encode(line) if line.isascii() else line.encode("cp932") for line in lines)
    require(group in ("messselect", "messselect2", "quiz") or len(data) == size, entry.key)
    return group, lines, [data]


def original(entry):
    """Reconstruct the original lines for the independent Japanese calibration."""
    text = CONTROL.sub("", entry.fields()[3]).replace("[86][A1]", "■")
    width = {"diary": 13, "profile": 18, "dictionary": 13}.get(entry.box)
    if width:
        return r"\n".join(text[i:i+width] for i in range(0, len(text), width))
    if entry.key == "EXE_2014":
        return r"\n".join([text[:3], text[3:6], text[6:8], text[8:]])
    if entry.key == "EXE_2044":
        return r"\n".join([text[:2], text[2:4], *(text[i:i+4] for i in range(4, 20, 4))])
    return text.replace("{line}", r"\n")


def check_script(name, raw, marked, edits):
    """Verify every literal and call, including the ones omitted by the viewer."""
    for before, after in zip(spc.calls(raw), spc.calls(marked), strict=True):
        require(before.function == after.function, f"{name}: syscall changed")
        for a, b in zip(before.literals, after.literals, strict=True):
            require(b.raw == edits.get(spc.CODE + a.offset, a.raw), f"{name}: unexpected text at {a.offset:x}")
        if after.function == "message":
            args = [t.raw for t in after.literals if t.pushed]
            require(all(len(t) < 256 for t in args) and sum(len(t)+1 for t in args) <= 640,
                    f"{name}: message buffer at {after.pc:x}")


def mark(tree, output):
    scripts = extract.members(tree / "SCR.NFP")
    sysfiles = {k: bytearray(v) for k, v in extract.members(tree / "SYS.NFP").items()}
    exe = bytearray((tree / extract.EXE).read_bytes())
    font = Font(sysfiles["FNT15X15.DAT"])
    dest = {**sysfiles, extract.EXE: exe}
    edits = defaultdict(dict)
    rows = ["#id\tgroup\tjp\ten"]
    japanese = rows.copy()
    keys = []
    for entry in extract.entries(tree):
        if entry.data:
            if entry.box == "strcmp" and entry.source == "S_000003.SPC":
                off, orig = entry.parts[0]
                key = SECRET[len(keys)] if len(keys) < len(SECRET) else unicodedata.normalize("NFKC", orig.decode("cp932"))
                edits[entry.source][off] = wide(key)
                keys.append(key)
            continue
        tag = token(len(rows))
        handler = message if entry.box == "message" else fixed
        group, lines, parts = handler(entry, tag, font)
        japanese.append("\t".join([entry.key, group, original(entry), ""]))
        rows.append("\t".join([entry.key, group, "", r"\n".join(lines)]))
        for (offset, orig), data in zip(entry.parts, parts, strict=True):
            if entry.source in scripts:
                edits[entry.source][offset] = data
            else:
                if entry.box == "sound_test":
                    require(len(data) <= 28, entry.key)
                    data = (data + b"\0").ljust(29, b" ")
                dest[entry.source][offset:offset+len(data)] = data
    require(len(keys) == 44 and len(rows) == 12634, "check extraction inventory")
    keyboard(sysfiles["KANJI.DAT"], font)
    for name, raw in scripts.items():
        scripts[name] = spc.rewrite(raw, edits[name])
        check_script(name, raw, scripts[name], edits[name])
    (tree / extract.EXE).write_bytes(exe)
    delta = archive(tree / "SCR.NFP", scripts)
    (output / "marker.tsv").write_text("\n".join(rows)+"\n", encoding="utf8")
    (output / "original.tsv").write_text("\n".join(japanese)+"\n", encoding="utf8")
    (output / "SCR.NFP").write_bytes((tree / "SCR.NFP").read_bytes())
    probe = [
        ("edge", font.encode(sample("MAX", 36))),
        ("face", b"@F_Y00\n\x81\x40" + font.encode(sample("MAX", 34))),
        ("counter", wide("01010101")),
        ("full", b"\n".join([font.encode(sample("ROW", 34))]*7)),
        ("odd", font.encode("Ryuta Tendo") + WAITS["{page}"] + b"\n" + font.encode("Go!")),
    ]
    (output / "probe.tsv").write_text("".join(f"{k}\t{v.hex()}\n" for k, v in probe), encoding="ascii")
    require(not archive(tree / "SYS.NFP", sysfiles), "SYS size changed")
    print(f"{len(rows)-1} markers, {len(font.codes)} pairs, SCR delta {delta} sectors")
    return delta
