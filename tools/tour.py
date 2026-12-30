"""Cold-boot scenes of the current build and shoot them.

    python -X utf8 tools/tour.py NAME=SCENE[:PRESSES] ...      e.g. aya=spc:A0002014:30 dic=dictionary:0

Presses Circle (Down with a `d` after the number, as dic=dictionary:3d) every 45 frames after the warp and shoots before each press, into work/qa/tour/NAME/."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STEP = 45


def tour(job):
    name, scene = job.split("=", 1)
    scene, _, presses = scene.rpartition(":")
    button = "down" if presses.endswith("d") else "circle"
    presses = presses.rstrip("d")
    out = ROOT / "work/qa/tour" / name
    out.mkdir(parents=True, exist_ok=True)
    start = 2900 if scene == "dictionary" else 1800
    taps = ",".join(f"[{start + STEP * i}]='{button}'" for i in range(int(presses)))
    shots = ",".join(str(start - 3 + STEP * i) for i in range(int(presses) + 1))
    with (out / "log.txt").open("w") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), "build/kimi_en.cue",
                               "--out", str(out), "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'",
                               "--var", "TAPS={" + taps + "}", "--frames", str(start + STEP * int(presses) + 5),
                               "--shots", shots, "--smoke"], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    print(name, "ok" if not code else f"FAILED, see {out / 'log.txt'}", flush=True)
    return code


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        sys.exit(max(pool.map(tour, sys.argv[1:])))
