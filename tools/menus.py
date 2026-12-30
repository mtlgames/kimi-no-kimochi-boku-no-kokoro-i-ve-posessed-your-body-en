"""Open every menu of the English build from a cold boot, page through all of it, and make the visual-QA sheets.

    python -X utf8 tools/menus.py [ROUTE ...] [--jobs 5] [--force] [--sheets] [--list]

Each route is one boot: warp.lua (or the title screen, with a save on the card) opens the menu, tools/debug/menus.lua
presses the buttons, takes the shots and logs the glyphs drawn. work/qa/menus/<ROUTE>/ gets the shots and log.txt, to
which this adds one "TEXT <n>" line per row of script/system.tsv whose glyphs were drawn (textcover.py). The sheets go
to work/qa/tour/menus/<ROUTE>_sheet_<nn>.png. A route runs again only when the build or its steps changed; --sheets
only makes the sheets again."""
import argparse
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image

import branches
import extract
import spc
import unpack
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "build/kimi_en.cue"
OUT, TOUR = ROOT / "work/qa/menus", ROOT / "work/qa/tour/menus"
SAVES = ROOT / "work/saves/qa"
RAM = 0x8000F800  # file offset -> address of the executable
SPACE = b"\x81\x40"
FULL, TEXT = (0, 0, 320, 240), (0, 0, 320, 184)

GRBDIARY = 0x800BC528
PROFILES, TABS = 11, 6
VARS, TARGETS = 0x800BC4F8, 0x800B24C4  # script variables; 76 records of 16 bytes: day, time, place, person, .., +8 on
PORTRAITS = {"portraits1": (21, 4, 2), "portraits2": (5, 5, 0), "portraits3": (6, 2, 1), "portraits4": (4, 5, 6)}


def early():
    """{route: what to hold in memory until its first step}"""
    out = {"sound": [("w", 0x800BEBDC, 0x0FFFFFFF)]}  # all 28 endings seen: every track is listed
    exe = (unpack.built(DISC) / extract.EXE).read_bytes()
    for name, (day, time, weekday) in PORTRAITS.items():
        table = [exe[TARGETS - RAM + 16 * i:][:4] for i in range(76)]
        out[name] = [(VARS, 0x2A, day), (VARS, 0x2B, time), (VARS, 0x2C, weekday)] + [
            ("h", TARGETS + 16 * i + 8, 1) for i, row in enumerate(table) if tuple(row[:2]) == (day, time)]
    return out


CARD_LINES = (0x80011B7C, 0x80011BA0)  # the two lines of the load screen's first text


def system():
    return {k: bytes(v) for k, v in extract.members(unpack.built(DISC) / "SYS.NFP").items()}


def rows_by_id(data):
    """{row id: the rows of text the game draws for it, spaces taken out} from the built disc."""
    exe = (unpack.built(DISC) / extract.EXE).read_bytes()
    out = {}

    def add(key, raw, width):
        cells = [raw[i:i + width] for i in range(0, len(raw), width)] if width else [raw]
        out[key] = [c for c in (pack(cell) for cell in cells) if c]

    raw, at = data["DIC.DAT"], 0
    while (key := struct.unpack_from("<i", raw, at)[0]) != -1:
        add(f"DIC_{key:04d}", raw[at + 13:at + 192].split(b"\0")[0], 26)
        at += 192
    raw = data["DIARY.DAT"]
    ends = struct.unpack_from("<450I", raw, 4)
    for i in range(449):
        add(f"DIARY_{i:04d}", raw[ends[i]:ends[i + 1] - 2], 26)
    raw = data["PROF.DAT"]
    for i in range(66):
        start = struct.unpack_from("<I", raw, 4 * i)[0]
        add(f"PROF_{i:04d}", raw[start:start + 252], 36)
    raw = data["SCHEDULE.DAT"]
    for i in range(36):
        add(f"SCHEDULE_{struct.unpack_from('<I', raw, 8 + 32 * i)[0]:04d}", raw[16 + 32 * i:40 + 32 * i].split(b"\0")[0], 0)
    for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines():
        key = line.split("\t")[0]
        if key.startswith("EXE_") and key != "EXE_2894":  # 2894: the title on the card, BIOS font
            at = int(key[4:], 16)
            add(key, exe[at:at + 64].split(b"\0")[0], 0)
    return out


def pack(cell):
    """The two-byte codes of a row as the log writes them, without the blank cells."""
    return "".join(cell[i:i + 2].hex().upper() for i in range(0, len(cell) - 1, 2) if cell[i:i + 2] != SPACE)


def quiz_rows():
    """{row id: bytes} of the songs, towns and questions the hidden quiz keeps in variables, from the built script."""
    def literals(raw):  # STRFREE of the variable, then the inline string
        code = bytes(raw)[spc.CODE:]
        return [(m.end(), code[m.end():m.end() + int.from_bytes(m[1], "little")].split(b"\0")[0])
                for m in re.finditer(rb"\x79\x80\x10(..)", code, re.S)]
    before = literals(branches.scripts()["S_URA___.SPC"])
    after = literals(extract.members(unpack.built(DISC) / "SCR.NFP")["S_URA___.SPC"])
    assert len(before) == len(after)
    return {f"S_URA____x{at:04X}": text for (at, _), (_, text) in zip(before, after)}


def titles(data):
    raw = data["STEST.DAT"]
    return {f"STEST_{i:04d}": raw[13 + 44 * i:42 + 44 * i].split(b"\0")[0].decode("ascii").rstrip() for i in range(110)}


def save(name, *edits):
    """A card made from the game-written one; each edit is one save.py argument list."""
    SAVES.mkdir(parents=True, exist_ok=True)
    out, base = SAVES / f"{name}.mcd", ROOT / "work/saves/base.mcd"
    for edit in edits:
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/save.py"), "edit", str(base), str(out), *edit],
                       check=True, stdout=subprocess.DEVNULL)
        base = out
    return out


def press(route):
    """'left:40 circle:240=load downx3:30' -> steps; '=name' takes a shot after the wait, xN repeats."""
    steps = []
    for part in route.split():
        key, wait, shot = re.fullmatch(r"([^:]+):(\d+)(?:=(\S+))?", part).groups()
        key, _, times = key.partition("x")
        steps += [(key, int(wait), shot, None)] * int(times or 1)
    return steps


def routes(data):
    """{route: (scene, card or None, first frame, steps, crop, shots a sheet)}"""
    out = {}
    out["dictionary"] = ("dictionary", None, 2750, press("-:60=d001") + [("down", 56, f"d{i:03d}", None)
                         for i in range(2, 367)], TEXT, 9)

    ends = struct.unpack_from("<450I", data["DIARY.DAT"], 4)
    height = [(ends[i + 1] - ends[i] - 2) // 26 for i in range(449)]
    days = [list(range(i, min(i + 6, 449))) for i in range(0, 449, 6)]
    for part in range(3):
        steps = press("left:60")
        for d, day in list(enumerate(days))[part::3]:
            ids = [i + 1 for i in day] + [0] * (6 - len(day))
            pokes = [(GRBDIARY, 3 + k, ids[2 * k] | ids[2 * k + 1] << 16) for k in range(3)]  # 9/1 is day 1
            steps.append(("circle", 150, f"y{d:02d}a", pokes))
            for n in range(-(-max(0, sum(height[i] for i in day) - 5) // 4)):
                steps.append(("down*40", 60, f"y{d:02d}{chr(98 + n)}", None))
            back = 10 * sum(height[i] for i in day) + 80 # the next visit starts where this one stopped scrolling
            steps += press(f"up*{back}:{back + 20} cross:90")
        out[f"diary{part + 1}"] = ("organizer_schedule", None, 2750, steps, TEXT, 9)

    dates = sorted({data["SCHEDULE.DAT"][8 + 32 * i + 4] for i in range(36)})
    steps, today = press("-:30=calendar"), 2
    for day in dates:
        steps += [("right", 24, None, None)] * (day - today)
        steps += press("circle:140 " + " down:50 ".join(f"-:20=s{day:02d}{k} right:50=s{day:02d}{k}2 right:50=s{day:02d}{k}3 right:50=s{day:02d}{k}4"
                                                      for k in "abcd") + " cross:100")
        today = day
    out["schedule"] = ("organizer_schedule", None, 2750, steps, FULL, 9)

    out["sound"] = ("sound_mode", None, 1850, press("-:30=t001 rightx3:30") + [("circle", 50, f"t{i:03d}", None)
                    for i in range(2, 111)], (0, 40, 320, 90), 36)

    enter = "left:40 down:40 circle:240=load circle:450=ask left:40=yes circle:400"
    everything = save("all", ["--unlock-all", "--copy-to-clear"])
    for part in range(3):
        steps = press(enter) + press("rightx%d:140" % (4 * part) if part else "")
        for who in range(4 * part, min(4 * part + 4, PROFILES)):
            steps += press(f"-:60=p{who:02d}_0")
            for tab in range(TABS):
                steps += press(f"circle:120=p{who:02d}_{tab + 1} cross:70 down:30")
            steps += press(f"circle:240=p{who:02d}_album rightx7:20 -:60=p{who:02d}_album2 leftx7:20 -:60 cross:240 down:40 right:140")
        out[f"profiles{part + 1}"] = ("title_menu", everything, 1650, steps, FULL, 9)

    out["name"] = ("name_entry", None, 1850, press(
        "-:60=last start:120=first start:150=confirm circle:100=again"
        " squarex2:40 -:20=a circle:60 downx1:40=tab2 circle:60=tab2in cross:60 down:40 circle:60=tab3in cross:60"
        " down:40 circle:60=tab4in cross:60 down:40 circle:60=tab5in cross:60 down:40 circle:60=tab6in"),
                   (0, 0, 368, 240), 9)

    # Every message of the card screens, two lines at a time in the game's own box.
    lines = [RAM + int(k[4:], 16) for k in ids_of(("memory_card", "save_slot", "card_confirm"))]
    steps = press("right:40 down:40")
    for n in range(0, len(lines), 2):
        pair = (lines[n:n + 2] + lines[:1])[:2]
        steps.append(("circle", 260, f"m{n // 2:02d}", [("copy", CARD_LINES[k], pair[k], 32) for k in (0, 1)]))
        steps += press("cross:260")
    out["card_messages"] = ("title_menu", None, 1650, steps, FULL, 9)

    # The slots with every time of day, the last day and the longest name; saving, overwriting, declining.
    wide = ["--family", "ＷＷＷＷ", "--first", "ＷＷＷＷ"]
    for n, times in enumerate(((1, 2, 3), (4, 5, 0))):  # morning, lunch break, after school; evening, noon, night
        card = save(f"times{n + 1}", *(["--slot", str(i), "--time", str(t), "--day", str(30 - i), "--wday", str((4 - i) % 7),
                                        "--unlock-all", *wide] for i, t in enumerate(times)), ["--copy-to-clear"])
        out[f"slots{n + 1}"] = ("title_menu", card, 1650, press(
            "right:40 down:40=menu circle:240=load circle:500=slot0 right:80=slot1 right:80=slot2 right:80=slot3"
            " circle:200=ask cross:120 circle:200 left:40=yes circle:600=loaded -:300=hub"
            " downx3:40 circle:500=name"), FULL, 9)  # the dictionary's first entry is the only text with the player's name
    out["save"] = ("save_menu", card, 2750, press(
        "circle:500=slots right:80=slot1 circle:200=overwrite left:40=yes circle:200=saving -:300=saved cross:200=quit"
        " cross:200=quit2 left:40 circle:200=left"), FULL, 9)

    out["title"] = ("title_menu", None, 1650, press(
        "-:40=new right:40=music down:40=continue left:40=memories up:40=settings"), FULL, 9)
    out["prompt"] = ("title", None, 1500, press(" ".join(f"-:20=p{i}" for i in range(6))), FULL, 9)
    out["credits"] = ("staff_credits", None, 4400, press(" ".join(f"-:110=r{i:03d}" for i in range(96))), FULL, 9)
    for scene, start in (("movemap", 2050), ("myroom", 2450)):
        out[scene] = (scene, None, start, press("-:30=a " + " ".join(f"{k}:50={k}{i}" for i in range(4) for k in
                      ("right", "down", "left", "up")) if scene == "movemap" else
                      "-:30=a " + " ".join(f"down:40=d{i}" for i in range(1, 7))), FULL, 9)
    # The people Hyota can possess, with their portraits: three times of day hold all eight.
    for name in PORTRAITS:
        out[name] = ("movemap", None, 2050, press("-:30=a " + " ".join(f"{k}:50={k}{i}" for i in range(6) for k in
                     ("right", "down"))), FULL, 9)
    out["config"] =("config", None, 1850, press("-:30=a " + " ".join(f"down:40=d{i:02d}" for i in range(1, 14))), FULL, 9)
    for n in (*range(7), 14):  # the hidden quiz asks one of seven home towns a run; 14 offers the last town
        out[f"quiz{n}"] = ("spc:S_URA___", None, 2000, press("-:5500"), TEXT, 9)
    out["mode_select"] = ("mode_select", None, 2100, press("-:30=a down:40=b down:40=c up:40=d circle:240=e"), FULL, 9)
    out["warning"] = ("warning", None, 1700, press("-:60=a -:60=b -:60=c -:60=d -:60=e"), FULL, 9)
    out["gameover"] = ("gameover", None, 1900, press("-:100=a circle:40 " + " ".join(f"circle:110=g{i}" for i in range(12))),
                       FULL, 9)
    return out


def ids_of(boxes):
    return [r[0] for r in (line.split("\t") for line in (ROOT / "build/english.tsv").read_text(encoding="utf-8").splitlines())
            if r[1] in boxes and r[0].startswith("EXE_")]


def lua(value):
    if value is None:
        return "nil"
    if isinstance(value, (list, tuple)):
        return "{ " + ", ".join(lua(v) for v in value) + " }"
    return f'"{value}"' if isinstance(value, str) else str(value)


def shown(folder, rows, names):
    """The ids whose text the log holds."""
    log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    drawn = "".join(re.findall(r"^GLYPHS (\w+)", log, re.M))
    drawn = "".join(c for c in (drawn[i:i + 4] for i in range(0, len(drawn), 4)) if c != "8140")
    small = "\n".join(re.findall(r"^SMALL (.*)", log, re.M)).upper()
    choices = {bytes.fromhex(c) for c in re.findall(r"^CHOICE (\w+)", log, re.M)}
    return [k for k, text in quiz_rows().items() if text in choices] + \
[k for k, cells in rows.items() if cells and all(c in drawn for c in cells)] + \
           [k for k, title in names.items() if title.upper() in small.split("\n")]


def sheets(name, crop, per):
    shots = [OUT / name / f"{line.split()[1]}.png" for line in
             (OUT / name / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines() if line.startswith("STEP ")]
    for old in TOUR.glob(f"{name}_sheet_*.png"):
        old.unlink()
    w, h = 2 * (crop[2] - crop[0]), 2 * (crop[3] - crop[1])
    for n in range(0, len(shots), per):
        group = shots[n:n + per]
        page = Image.new("RGB", (3 * (w + 4), -(-len(group) // 3) * (h + 4)), (255, 0, 255))
        for i, shot in enumerate(group):
            page.paste(Image.open(shot).convert("RGB").crop(crop).resize((w, h), Image.NEAREST), (i % 3 * (w + 4), i // 3 * (h + 4)))
        page.save(TOUR / f"{name}_sheet_{n // per + 1:02d}.png")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--sheets", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    data = system()
    table, rows, names, held = routes(data), rows_by_id(data), titles(data), early()
    if a.list:
        print("\n".join(f"{n}\t{len(r[3])} steps\t{r[2] + sum(s[1] for s in r[3])} frames" for n, r in table.items()))
        return 0
    TOUR.mkdir(parents=True, exist_ok=True)
    number = dict(line.split("\t") for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines())
    engine = hashlib.sha1((DISC.with_suffix(".bin")).read_bytes())
    for file in ("menus.lua", "warp.lua"):
        engine.update((ROOT / "tools/debug" / file).read_bytes())

    def key(name):
        scene, card, start, steps, _, _ = table[name]
        return hashlib.sha1(engine.digest() + repr((name, scene, start, steps, held.get(name))).encode() + (card.read_bytes() if card else b"")).hexdigest()

    def run(name):
        scene, card, start, steps, crop, per = table[name]
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        for shot in folder.glob("*.png"):
            shot.unlink()
        (folder / "strings.tsv").write_bytes((ROOT / "build/strings.tsv").read_bytes())
        (folder / "steps.lua").write_text(f"return {{ start = {start}, early = {lua(held.get(name))}, "
                                          f"quiz = {name[4:] if name.startswith('quiz') else 'nil'},\n" +"".join(
            f"  {lua((k, w, s or 'false', p))},\n".replace('"false"', "false") for k, w, s, p in steps) + "}\n", encoding="utf-8")
        code = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(DISC), "--out", str(folder),
                             *(["--sav", str(card)] if card else []), "--debugger",
                             "--frames", str(start + sum(s[1] for s in steps) + 300),
                             "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/menus.lua"),
                             "--var", f"SCENE='{scene}'", "--var", "UNLOCK=1",
                             "--var", f"STEPS_FILE='{(folder / 'steps.lua').as_posix()}'"], folder / "run.log", 900)
        log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
        if code or "\nDONE" not in log:
            print(name, f"emulator exit {code}, not finished", flush=True)
            return 1
        ids = shown(folder, rows, names)
        with (folder / "log.txt").open("a", encoding="utf-8", newline="\n") as f:
            f.write("".join(f"TEXT {number[k]}\n" for k in ids if k in number))
        sheets(name, crop, per)
        print(name, f"ok, {len(ids)} rows", flush=True)
        return 0

    wanted = a.names or list(table)
    if a.sheets:
        for name in wanted:
            sheets(name, *table[name][4:])
        return 0
    result = pool.run_pool(wanted, run, workers=a.jobs, key=(lambda n: "force" if a.force else key(n)),
                           marker=lambda n: OUT / n / "done", cost=lambda n: sum(s[1] for s in table[n][3]))
    bad = [n for n, r in result.items() if r.startswith("FAIL")]
    print(f"{len(result)} routes: {len(bad)} failed {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
