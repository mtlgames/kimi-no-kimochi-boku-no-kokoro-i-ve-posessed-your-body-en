"""Phase 7 gate: the English builds with everything inserted, writes only where it should, boots, the script and the
graphics pass lint, and docs/polish.md is fully ticked.

    python -X utf8 tools/phase7.py"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import build  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import patches  # noqa: E402
import unpack  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
STEPS = [["tools/batches.py", "lint"], ["tools/check.py"], ["tools/gfx.py", "--check"], ["tools/movie.py", "--check"]]
# SYS.NFP files written whole: the dictionary and diary grow, the name-entry grids and the font's pairs are new
REWRITTEN = {"DIC.DAT", "DIARY.DAT", "KANJI.DAT", "FNT15X15.DAT"}
SLOT = {"schedule": 24, "sound_test": 29}  # fields longer than the Japanese in them


def exe_ranges(original, entries):
    """Every place in SLPS_022.71 the build may write, as file offsets."""
    spans = [(e.parts[0][0], len(e.parts[0][1])) for e in entries if e.source == extract.EXE]
    words = patches.DICTIONARY + patches.SCHEDULE + patches.CARD_TITLE + patches.GIVEN_NAME_FIRST + patches.MOVEMAP
    spans += [(address - patches.LOAD, 4) for address, *_ in words]
    for line in (ROOT / "gfx" / "cells.txt").read_text(encoding="utf-8").splitlines()[1:]:
        spans.append((int(line.split("\t")[0], 16) - patches.LOAD + 8, 14))  # a sprite record's cell
    spans += [(0x80043A1C - patches.LOAD, 0x80),  # card title and lyrics stub, in the unused compressor
              (0x80060684 - patches.LOAD, 4), (0x80060C78 - patches.LOAD, 4),  # lyrics hooks
              (0x10, 4), (0x1C, 4),  # header: entry point and size
              (len(original), 0x10000)]  # the appended lyrics blob
    return spans


def romdiff(name, old, new, spans, tmp):
    (tmp / "old").write_bytes(old)
    (tmp / "new").write_bytes(new)
    allowed = [f"{a:X}-{a + n - 1:X}" for a, n in spans]
    run = subprocess.run(PY + [str(Path(SKILL) / "scripts" / "romdiff.py"), str(tmp / "old"), str(tmp / "new"), *allowed],
                         capture_output=True, text=True, encoding="utf-8")
    return [] if run.returncode == 0 else [f"{name}: {(run.stdout + run.stderr).strip()[-600:]}"]


def scope(tmp):
    """Problems of build/ against the original disc, file by file."""
    trees = []
    for side, cue in (("jp", next((ROOT / "rom").glob("*.cue"))), ("en", build.BUILD / build.CUE)):
        unpack.extract(cue, tmp / side)
        trees.append(tmp / side / "tree")
    old, new = trees
    names = [sorted(p.relative_to(t).as_posix() for p in t.rglob("*") if p.is_file()) for t in trees]
    if names[0] != names[1]:
        return ["the file list changed"]
    entries = list(extract.entries(old))
    images = {image.split("/")[0] + "/" + image.split("/")[1] for image in gfx.redrawn(gfx.Source(old))}
    archives = {"SCR.NFP", "SYS.NFP"} | {image.split("/")[0] + ".NFP" for image in images}
    bad = []
    audio = ROOT / "rom" / build.check_rom.check()[1].name
    if audio.read_bytes() != (build.BUILD / build.AUDIO).read_bytes():
        bad.append("the audio track changed")
    for name in names[0]:
        a, b = (old / name).read_bytes(), (new / name).read_bytes()
        if name == extract.EXE:
            bad += romdiff(name, a, b, exe_ranges(a, entries), tmp)
        elif name in archives and name != "SCR.NFP":  # scripts are relocated as a whole (tests/test_scenes.py)
            before, after = extract.members(old / name), extract.members(new / name)
            if list(before) != list(after):
                bad.append(f"{name}: the member list changed")
                continue
            for member, data in before.items():
                if data == after[member] or f"{name[:-4]}/{member}" in images:
                    continue
                if name == "SYS.NFP" and member in REWRITTEN:
                    continue
                spans = [(e.parts[0][0], max(len(e.parts[0][1]), SLOT.get(e.box, 0)))
                         for e in entries if name == "SYS.NFP" and e.source == member]
                bad += romdiff(f"{name}/{member}", data, after[member], spans, tmp) if spans else \
                    [f"{name}/{member}: changed, and nothing should write it"]
        elif name not in archives and a != b:
            bad.append(f"{name}: changed, and nothing should write it")
    return bad


def polish():
    text = (ROOT / "docs" / "polish.md").read_text(encoding="utf-8")
    boxes = re.findall(r"^\s*- \[(.)\]", text, re.M)
    left = boxes.count(" ")
    return [] if boxes and not left else [f"docs/polish.md: {left} of {len(boxes)} items not ticked"]


def step(title, problems):
    print(f"[{'FAILED' if problems else 'ok'}] {title}" + "".join(f"\n{p}" for p in problems), flush=True)
    return bool(problems)


def command(args):
    run = subprocess.run(PY + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return step(" ".join(args), [] if run.returncode == 0 else [(run.stdout + run.stderr).strip()[-2000:]])


def main():
    failed = sum(command(args) for args in STEPS)
    failed += step("docs/polish.md is fully ticked", polish())
    if command(["build.py"]):
        return 1
    with tempfile.TemporaryDirectory(dir=build.BUILD) as tmp:
        failed += step("the build writes only text, images, patches and free space", scope(Path(tmp)))
    failed += command(["tools/smoke.py"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
