"""Show every redrawn picture of BGT.NFP in the game, on the English and on the original disc, and pair the shots.

    python -X utf8 tools/pictures.py [NAME ...]        e.g. EF034 END013

Two cold boots a disc through tools/debug/pictures.lua -> work/qa/pictures/{en,jp}/<NAME>.png, then sheets of three
pairs (English left, original right, 2x) in work/qa/tour/pictures/. Fails when a picture is missing, flat, or shows the
same pixels on both discs."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

import gfx
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
OUT, TOUR = ROOT / "work/qa/pictures", ROOT / "work/qa/tour/pictures"
PER, PARTS, JOBS = 3, 2, 2


def names():
    return sorted({n[4:-4].upper() for g in gfx.groups() for r in gfx.rows(g)
                   if (n := r["image"]).startswith("BGT/") and n.endswith(".TIM")})


def show(job):
    disc, cue, part, wanted = job
    out = OUT / f"{disc}_{part}"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    with (out / "run.log").open("w") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(cue), "--out", str(out),
                               "--debugger", "--frames", str(2500 + 400 * len(wanted)),
                               "--script", "tools/debug/warp.lua", "--script", "tools/debug/pictures.lua",
                               "--var", "SCENE='spc:A0002014'",
                               "--var", "PICTURES={" + ",".join(f"'{n}'" for n in wanted) + "}"],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    (OUT / disc).mkdir(exist_ok=True)
    for n in wanted:
        if (out / f"{n}.png").exists():
            (out / f"{n}.png").replace(OUT / disc / f"{n}.png")
    return code


def sheets(wanted):
    """[problems]; writes the sheets."""
    problems, pairs = [], []
    for n in wanted:
        files = [OUT / d / f"{n}.png" for d in ("en", "jp")]
        if not all(f.exists() for f in files):
            problems.append(f"{n}: not shown on {[f.parent.name for f in files if not f.exists()]}")
            continue
        en, jp = (Image.open(f).convert("RGB") for f in files)
        if any(lo == hi for lo, hi in en.getextrema()) and all(lo == hi for lo, hi in en.getextrema()):
            problems.append(f"{n}: flat")
        if en.size == jp.size and not ImageChops.difference(en, jp).getbbox():
            problems.append(f"{n}: same as the original")
        pairs.append((n, en, jp))
    TOUR.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(pairs), PER):
        group = pairs[start:start + PER]
        page = Image.new("RGB", (2 * 644, len(group) * 484), (255, 0, 255))
        for i, (_, en, jp) in enumerate(group):
            page.paste(en.resize((640, 480), Image.NEAREST), (0, i * 484))
            page.paste(jp.resize((640, 480), Image.NEAREST), (644, i * 484))
        page.save(TOUR / ("_".join(n for n, _, _ in group) + "_sheet.png"))
    return problems


def main():
    wanted = [n.upper() for n in sys.argv[1:]] or names()
    parts = [p for i in range(PARTS) if (p := wanted[i::PARTS])]
    discs = {"en": ROOT / "build/kimi_en.cue", "jp": next((ROOT / "rom").glob("*.cue"))}
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(JOBS) as pool:
        codes = list(pool.map(show, [(d, cue, i, p) for d, cue in discs.items() for i, p in enumerate(parts)]))
    problems = sheets(wanted) + [f"emulator exit {c}" for c in codes if c]
    print("\n".join(problems))
    print(f"{len(wanted)} pictures, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
