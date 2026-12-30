"""Cold-boot the marker disc and enforce the per-window budgets.

With scene names, repeat just those extra routes on the existing build.
"""
import mmap
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL
from spc import require

SCRIPTS = Path(SKILL) / "scripts"

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "work/qa/marker"
PY = [sys.executable, "-X", "utf8"]
DISC = "build/kimi_en.cue"
SCENES = {
    "name": ("name_entry", "1900 -;6 start;120 -;6 start;150 -;6 circle;100 -"),
    "save": ("save_menu", "2750 -;6 circle;420 -;6 circle;180 -;6 left;60 -;6 circle;700 -"),
    "load": ("load_menu", "2750 -;6 circle;420 -;6 circle;180 -"),
    "past": ("organizer_schedule", "2750 -;6 left;90 -;6 circle;200 -;" + "6 down;60 -;" * 20),
    "pairs": ("name_entry", "1900 -;6 left;60 -;6 down;60 -;6 down;60 -;6 circle;210 -;6 circle;100 -"),
    "dic": ("dictionary", "2750 -;6 right;160 -;6 down;140 -"),
    "quiz": ("spc:T0018004", "1800 -;" + "6 circle;30 -;" * 17 + "6 down;50 -;" + "6 circle;30 -;" * 10 + "170 -"),
}


def tour(name):
    scene, route = SCENES[name]
    out = QA / name
    out.mkdir(exist_ok=True, parents=True)
    start = int(route.split()[0])
    taps = []
    end = 0
    for step in route.rstrip(";").split(";"):
        length, button = step.split()
        if button != "-":
            taps.append(f"[{end}]='{button}'")
        end += int(length)
    args = PY + [str(SCRIPTS / "emu.py"), DISC, "--out", str(out),
                 "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'",
                 "--var", "TAPS={" + ",".join(taps) + "}", "--frames", str(end),
                 "--shots", ",".join(map(str, range(start, end, 60))), "--smoke"]
    if name == "load":
        args += ["--sav", "work/saves/base.mcd"]
    with (QA / (name + ".log")).open("w") as log:
        subprocess.run(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    print("ok", name, flush=True)


def verify_disc():
    # Check the packed sector payloads, not only the loose directory that
    # mkpsxiso was asked to consume. The SCR directory has 256 members.
    archive = (ROOT / "build/SCR.NFP").read_bytes()
    with (ROOT / "build/kimi_en.bin").open("rb") as stream, mmap.mmap(
            stream.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        pos = raw.find(archive[:2048])
        require(pos >= 0 and pos % 2352 == 24, "missing SCR in raw Mode 2 sectors")
        for i in range(0, len(archive), 2048):
            require(raw[pos:pos+2048] == archive[i:i+2048], f"wrong SCR payload at {i:x}")
            pos += 2352


def extra_checks():
    card = QA / "save/memcard1.mcd"
    block = card.read_bytes()[8192:8192+512]
    title = unicodedata.normalize("NFKC", block[4:42].decode("cp932"))
    rows = (ROOT / "build/marker.tsv").read_text(encoding="utf8").splitlines()
    expected, = [row.split("\t")[3] for row in rows if row.startswith("EXE_2894\t")]
    require(block[:2] == b"SC" and title == expected and not block[42],
            "game did not write the marker title")
    subprocess.run(PY + ["tools/debug/card_browser.py", DISC, "--out", str(QA / "bios"),
                         "--sav", str(card), "--route-str",
                         "1500 -;6 circle;400 -;6 circle;500 -;6 left;120 -;6 down;90 -;6 circle;150 -",
                         "--smoke"], cwd=ROOT, check=True)
    probe = QA / "probe"
    subprocess.run(PY + [str(SCRIPTS / "emu.py"), DISC, "--out", str(probe), "--debugger",
                         "--frames", "4100", "--script", "tools/debug/string_viewer.lua",
                         "--var", f"LIST_FILE={(ROOT / 'build/probe.tsv').as_posix()!r}"],
                   cwd=ROOT, check=True)
    for tag in ("edge_p1", "face_p1", "counter_p1", "full_p1", "odd_p1", "odd_p2"):
        require((probe / f"v_{tag}.png").is_file(), f"missing stress shot {tag}")


def widths():
    # JP uses different units in the sprite font and goes into the right margin
    # in dialogue. Test it separately so it cannot enlarge the English budget.
    jp = QA / "original-boxes.tsv"
    layout = (ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()
    original = []
    for row in layout:
        if not row or row.startswith("#"):
            continue
        group, wrap, limit, shot, comment, jp_limit = row.split("\t")
        original.append("\t".join([group, wrap, jp_limit, shot, comment]))
    jp.write_text("\n".join(original)+"\n", encoding="utf8")
    for text, boxes in (("original", jp), ("marker", "docs/boxes.tsv")):
        subprocess.run(PY + [str(SCRIPTS / "boxes.py"), f"build/{text}.tsv", str(boxes)],
                       cwd=ROOT, check=True)


def main():
    if len(sys.argv) > 1:
        names = sys.argv[1:]
    else:
        subprocess.run(PY + ["build.py", "--marker"], cwd=ROOT, check=True)
        verify_disc()
        for command in (["tools/smoke.py"], ["tools/debug/regen.py"]):
            subprocess.run(PY + command, cwd=ROOT, check=True)
        names = SCENES
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(tour, names))
    if len(sys.argv) == 1:
        extra_checks()
        widths()


if __name__ == "__main__":
    main()
