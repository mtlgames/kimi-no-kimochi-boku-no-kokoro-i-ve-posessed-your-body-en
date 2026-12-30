"""Unpack the original disc into work/disc/ (tree/ and layout.xml) with dumpsxiso.

    python -X utf8 tools/unpack.py [--force]

Everything that reads game files (tests, extract, build) uses work/disc/tree; a finished unpack is not repeated."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "work/disc"
TREE = DISC / "tree"
LAYOUT = DISC / "layout.xml"


def tool(name):
    hit = next((ROOT / "tools/mkpsxiso").rglob(name + ".exe"), None) or \
        next((p for p in (ROOT / "tools/mkpsxiso").rglob(name) if p.is_file()), None)
    if not hit:
        sys.exit("mkpsxiso missing: python tools/skill.py fetch_emu.py mkpsxiso")
    return str(hit)


def unpack(force=False):
    if LAYOUT.exists() and (TREE / "SCR.NFP").exists() and not force:
        return
    check_rom.check()
    DISC.mkdir(parents=True, exist_ok=True)
    cue = next((ROOT / "rom").glob("*.cue"))
    # relative -x: dumpsxiso writes it verbatim into layout.xml
    subprocess.run([tool("dumpsxiso"), "-x", "work/disc/tree", "-s", "work/disc/layout.xml",
                    str(cue.relative_to(ROOT))], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    unpack("--force" in sys.argv)
    print("unpacked:", TREE)
