"""Unpack the original disc into work/disc/ (tree/ and layout.xml) with dumpsxiso.

    python -X utf8 tools/unpack.py [--force]

Analysis tools reuse work/disc/tree. The build extracts a fresh tree for each run."""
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


def extract(cue, disc):
    """Extract a verified disc. Relative paths keep the layout portable."""
    disc.mkdir(parents=True, exist_ok=True)
    subprocess.run([tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(cue.resolve())],
                   cwd=disc, check=True, stdout=subprocess.DEVNULL)


def unpack(force=False):
    if LAYOUT.exists() and (TREE / "SCR.NFP").exists() and not force:
        return
    check_rom.check()
    cue = next((ROOT / "rom").glob("*.cue"))
    extract(cue, DISC)


def built(cue):
    """The tree of a built disc, unpacked once per build into work/built/ (extraction takes a minute). For QA tools;
    tools/verify.py unpacks afresh."""
    image = Path(cue).with_suffix(".bin").stat()
    disc, stamp = ROOT / "work/built", f"{Path(cue).resolve()} {image.st_size} {image.st_mtime_ns}"
    note = disc / "stamp.txt"
    if not note.exists() or note.read_text(encoding="utf-8") != stamp:
        note.unlink(missing_ok=True)
        extract(Path(cue), disc)
        note.write_text(stamp, encoding="utf-8")
    return disc / "tree"


if __name__ == "__main__":
    unpack("--force" in sys.argv)
    print("unpacked:", TREE)
