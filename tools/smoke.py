"""Cold-boot smoke test: boot a disc headless, press circle through to the name entry, fail on a flat last frame.

    python -X utf8 tools/smoke.py [DISC.cue]

Default disc: build/kimi_en.cue once it has been built, else the original dump."""
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SKILL  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def default_disc():
    built = ROOT / "build/kimi_en.cue"
    return built if built.exists() else next((ROOT / "rom").glob("*.cue"))


def main():
    disc = Path(sys.argv[1]) if len(sys.argv) > 1 else default_disc()
    print("smoke:", disc.name, flush=True)
    return subprocess.call([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(disc),
                            "--out", str(ROOT / "work/qa/smoke"), "--route", str(ROOT / "tools/routes/boot.txt"),
                            "--smoke"], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
