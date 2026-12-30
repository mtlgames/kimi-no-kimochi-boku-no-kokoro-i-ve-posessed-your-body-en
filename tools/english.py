"""Write the English of script/*.tsv into an unpacked, hash-verified disc tree."""
from collections import defaultdict
from pathlib import Path

import extract
import patches
import scenes
import spc
import textform
from insert import archive
from latin import Font

ROOT = Path(__file__).resolve().parents[1]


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


def insert(tree, output):
    """Returns how many sectors the disc grew."""
    en = translations()
    scripts = extract.members(tree / "SCR.NFP")
    system = {k: bytearray(v) for k, v in extract.members(tree / "SYS.NFP").items()}
    exe = bytearray((tree / extract.EXE).read_bytes())
    font = Font(system["FNT15X15.DAT"])
    blocks, edits, dic = defaultdict(dict), defaultdict(dict), {}
    spans = {name: scenes.message_spans(raw) for name, raw in scripts.items()}
    for entry in extract.entries(tree):
        if entry.data or entry.key not in en:
            continue
        text = en[entry.key]
        first = entry.parts[0][0] - spc.CODE - 3
        if entry.box == "message" and first in spans.get(entry.source, ()):
            blocks[entry.source][first] = (entry.fields()[3], text, bool(entry.speaker))
        elif entry.box in ("messselect", "messselect2"):
            edits[entry.source][entry.parts[0][0]] = scenes.encode_row(text, font)
        elif entry.box == "dictionary":
            rows = textform.rows("dictionary", False, text)
            rows += [""] * (6 - len(rows))
            dic[int(entry.key.rsplit("_", 1)[1])] = b"".join(font.encode(r.ljust(26)) for r in rows)
    for name, raw in scripts.items():
        scripts[name] = scenes.rewrite(raw, edits[name], scenes.paginate(raw, blocks[name], font))
    patches.apply(exe, patches.DICTIONARY)
    system["DIC.DAT"] = patches.dictionary(system["DIC.DAT"], dic)
    (tree / extract.EXE).write_bytes(exe)
    grown = archive(tree / "SCR.NFP", scripts) + archive(tree / "SYS.NFP", system)
    print(f"{len(en)} rows in English, {len(font.codes)} pairs, {grown} sectors added")
    return grown
