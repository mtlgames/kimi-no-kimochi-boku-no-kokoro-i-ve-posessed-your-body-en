"""Regenerate the debug savestate library and boot-check edited saves via scene_states.py.

    python -X utf8 tools/debug/regen.py [--resume] [--jobs 4] [extra scene_states.py args...]

Default disc: build/kimi_en.cue once it exists, else the original dump in rom/*.cue."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SAV_ROUTE = "1550 -;6 circle;90 -;6 right;60 -;6 circle;300 -;6 circle;350 -;6 circle;90 -;6 left;60 -;6 circle;750 -"
SAV_FLAG = "801303EC=CC"  # tsk_myroom (0x8007FFCC) active in task slot 62 after loading save


def default_disc() -> Path:
    built = ROOT / "build/kimi_en.cue"
    return built if built.exists() else next((ROOT / "rom").glob("*.cue"))


def main(argv=None) -> int:
    extra = list(sys.argv[1:] if argv is None else argv)
    disc = default_disc()
    cmd = [
        sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/scene_states.py"),
        "regen", str(ROOT / "tools/debug/scenes.tsv"),
        "--rom", str(disc),
        "--warp", str(ROOT / "tools/debug/warp.lua"),
        "--out", str(ROOT / "work/states"),
        "--sav-cases", str(ROOT / "work/saves/*.mcd"),
        "--sav-route", SAV_ROUTE,
        "--sav-flag", SAV_FLAG,
    ]
    if not any(a == "--jobs" or a.startswith("--jobs=") for a in extra):
        cmd += ["--jobs", "4"]
    cmd += extra
    return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
