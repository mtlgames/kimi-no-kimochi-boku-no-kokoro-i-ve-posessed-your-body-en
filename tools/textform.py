"""The translator's view of a script row, and how its English wraps in the box.

script/*.tsv keeps the original's arguments, face tags and voice cues in `jp`. Translators see and write plain
sentences instead: view() drops what the layout can restore on its own (leading @V/@F tags, {line} wraps, indents,
the closing {page}/{wait}, blank rows that centre a line) and keeps the rest as short tokens:

    <d63>word</d>   dictionary link number 63 (@D_0063 .. @D_FFFF): the highlight must stay on the matching English
    {page}          the game waits for a button here, then goes on below the same text on a new row
    {wait}          the same, and the box is cleared after it (only seen inside a line in 7 rows)
    {face:K}        the portrait changes to K; {voice} the next voice clip starts
    {line}          a deliberate line break (free: wraps are automatic)

`en` in script/*.tsv is written in this form. rows() wraps it for the measured boxes in docs/boxes.tsv.
"""
import re

RAW = re.compile(r"@[Vv]._.{8}|@[Ff]_(?:\w\w\d|S0)|@D_(?:\d{4}|FFFF)|@P_\d\d|\{page\}|\{wait\}")
TOKEN = re.compile(r"<d\d+>|</d>|\{(?:page|wait|voice|line|face:\w+|p\d\d)\}")
ICONS = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"
FACES = {
    "M": "Hero", "Y": "Yuuka", "C": "Chiaki", "A": "Aya", "T": "Yuko-sensei", "E": "Emiri", "K": "Keigo",
    "B": "Yuta", "D": "Alnico (dog)", "F": "Miyazaki", "G": "Genichiro", "H": "Masayo", "O": "Hero's mother/woman",
    "P": "Aya's father", "Q": "Aya's mother", "R": "Hazuki", "S": "Sayaka", "X": "Makita-sensei",
    "1": "girl 1", "2": "girl 2", "3": "girl 3", "4": "boy 4", "5": "boy 5", "6": "boy 6",
    "7": "man 7", "8": "man 8", "9": "woman 9",
}
# box: (characters per row, rows) of English; 0 rows = no limit (dialogue gets extra boxes at insertion)
BOXES = {
    "message": (34, 0), "portrait": (32, 0), "messselect": (34, 1), "messselect2": (34, 1), "quiz": (34, 1),
    "fukidashi": (8, 1), "dictionary": (26, 6), "diary": (26, 0), "profile": (36, 7), "schedule": (20, 1),
    "sound_test": (26, 1), "save_slot": (32, 1), "memory_card": (32, 1), "name_entry": (20, 6),
    "card_title": (31, 1), "default_name": (8, 1), "counter": (2, 1),
}
CELLS = {"dictionary": 13, "diary": 13, "profile": 18}


def face(tag):
    return FACES.get(tag[3].upper(), tag)


def short(tag):
    """One raw code as its token."""
    if tag[0] == "{":
        return tag
    kind = tag[1].upper()
    if kind == "D":
        return "</d>" if tag.endswith("FFFF") else f"<d{int(tag[3:])}>"
    if kind == "F":
        return "{face:%s}" % tag[3].upper()
    return "{voice}" if kind == "V" else "{p%s}" % tag[3:]


def join(rows, full):
    """Rows of one paragraph run together; a row that stops short of `full` cells ended on purpose."""
    out, ended = "", False
    for text, used, hard in rows:
        if out and ended and not out.endswith("}"):
            out += "{line}"
        out += text
        ended = hard or used < full
    return out


def split_message(jp):
    """(leading codes, blank rows, body arguments, closing code) of a raw message."""
    args = jp.split("{line}")
    lead = []
    while args and RAW.search(args[0]) and not RAW.sub("", args[0]).strip("　") and "{" not in args[0] and "@D" not in args[0]:
        lead.append(args.pop(0))
    blank = 0
    while len(args) > 1 and not args[0].strip("　"):
        args.pop(0)
        blank += 1
    close = ""
    if args and (m := re.search(r"\{(?:page|wait)\}(?=　*$)", args[-1])):
        close = m[0]
        args[-1] = args[-1][:m.start()] + args[-1][m.end():]
        if len(args) > 1 and not args[-1].strip("　"):
            args.pop()
    return lead, blank, args, close


def centred(args):
    shown = [a for a in args if RAW.sub("", a).strip("　")]
    return bool(shown) and all(a.startswith("　　　") for a in shown)


def view(box, jp):
    """The Japanese as a translator sees it."""
    if box == "message":
        _, _, args, _ = split_message(jp.replace("[86][A1]", ""))
        middle = centred(args)
        rows = []
        for a in args:
            bare = RAW.sub("", a)
            text = RAW.sub(lambda m: short(m[0]), a).strip("　")
            rows.append((text, len(bare), middle))
        return join(rows, 16)
    if box in CELLS:
        n = CELLS[box]
        rows = [jp[i:i + n] for i in range(0, len(jp), n)]
        while rows and not rows[-1].strip("　"):
            rows.pop()
        return join([(r.strip("　"), len(r.rstrip("　")), box == "dictionary" and not i)
                     for i, r in enumerate(rows) if r.strip("　")], n)
    return jp.strip("　")


#: voiced lines whose speaker the face and voice letter get wrong (story review); by voice clip
SPEAKERS = {"a0026335": "Yuta", "a0026350": "Yuta", "AA028110": "Aya"}


def speaker(tags, jp, last):
    """(name to show, face to carry on to a voiced line with no portrait of its own)."""
    voice = re.search(r"@[Vv](.)_", jp)
    clip = re.search(r"@[Vv]._(\w+)", jp)
    if clip and clip[1] in SPEAKERS:
        return SPEAKERS[clip[1]], last
    if tags:
        last = face(tags.split(",")[0])
    elif not voice:
        return "", last
    name = last or "?"
    if voice and voice[1] == "H":
        name = "Hero" if name == "Hero" else f"Hero in {name}'s body"
    return name if tags else f"{name} (cont.)", last


def wrap(text, width):
    """Greedy word wrap of one paragraph; tokens take no room, an icon takes two cells."""
    out, line, used = [], "", 0
    for word in text.split(" "):
        n = cells(word)
        if line and used + 1 + n > width:
            out.append(line)
            line, used = word, n
        else:
            used += n + (1 if line else 0)
            line = f"{line} {word}" if line else word
    return out + [line]


def cells(text):
    return sum(2 if ord(c) > 126 else 1 for c in TOKEN.sub("", text))


def rows(box, portrait, en):
    """The English as drawn: one string per row."""
    width = BOXES["portrait" if box == "message" and portrait else box][0]
    out = []
    for para in re.split(r"\{line\}|(?<=\{page\})|(?<=\{wait\})", en):
        if para.strip() or "{line}" in en:
            out += wrap(para.strip(), width)
    return out


def problems(box, portrait, en):
    """What does not fit, as the check reports it."""
    group = "portrait" if box == "message" and portrait else box
    width, most = BOXES[group]
    got = rows(box, portrait, en)
    out = [f"{cells(r)} characters in a {width}-character row: {r!r}" for r in got if cells(r) > width]
    if most and len(got) > most:
        out.append(f"{len(got)} rows of {width}, the box holds {most}")
    if box == "dictionary" and "{line}" not in en:
        out.append("dictionary entry needs its title, then {line}, then the text")
    elif box == "dictionary" and cells(en.split("{line}")[0]) > width:
        out.append(f"title over {width}")
    return out
