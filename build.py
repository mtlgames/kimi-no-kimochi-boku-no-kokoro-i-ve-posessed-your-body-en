"""Rebuild SLPS-02271 with its original two-track layout.

    python -X utf8 build.py               the English build
    python -X utf8 build.py --japanese    repack with no edits (byte-identical to the original)
    python -X utf8 build.py --marker      the width-test build"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from tools import check_rom, unpack

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
DATA = "kimi_en.bin"
AUDIO = "kimi_en_track2.bin"
CUE = "kimi_en.cue"


def cue_sheet(data, audio):
    return f'''FILE "{data}" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
FILE "{audio}" BINARY
  TRACK 02 AUDIO
    INDEX 00 00:00:00
    INDEX 01 00:02:00
'''


def cue_lines(text):
    """Ignore blank lines and indentation, preserving spaces in quoted paths."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def repack(disc, output, data_size, audio_size):
    """mkpsxiso joins both tracks. Keep the full 150-sector pregap on Track 2."""
    subprocess.run([unpack.tool("mkpsxiso"), "-q", "-y", "-o", DATA, "-c", CUE, "layout.xml"],
                   cwd=disc, check=True)
    image = disc / DATA
    if image.stat().st_size != data_size + audio_size:
        raise ValueError("Rebuilt disc size changed. Check the file sizes and track layout.")
    with image.open("r+b") as combined, (disc / AUDIO).open("wb") as audio:
        combined.seek(data_size)
        shutil.copyfileobj(combined, audio)
        combined.truncate(data_size)
    (disc / CUE).write_text(cue_sheet(DATA, AUDIO), encoding="ascii")
    for name in (DATA, AUDIO, CUE):
        os.replace(disc / name, output / name)


def build(output=BUILD, *, marker=False, english=False):
    data, audio = check_rom.check()
    cue, = (ROOT / "rom").glob("*.cue")
    expected = cue_sheet(data.name, audio.name)
    if cue_lines(cue.read_text(encoding="utf-8-sig")) != cue_lines(expected):
        raise ValueError(f"{cue.name}: expected the two tracks in rom.sha1 and a 2-second audio pregap")

    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        disc = Path(tmp)
        unpack.extract(cue, disc)
        size = data.stat().st_size
        if marker:
            from insert import mark
            size += mark(disc / "tree", output) * 2352
        elif english:
            from english import insert
            size += insert(disc / "tree", output) * 2352
        repack(disc, output, size, audio.stat().st_size)
        if not marker and output == BUILD and (output / "marker.tsv").exists():
            (output / "SCR.NFP").unlink(missing_ok=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument("--marker", action="store_true", help="insert the width-test script and English font")
    kind.add_argument("--japanese", action="store_true", help="repack with no edits")
    args = parser.parse_args()
    build(marker=args.marker, english=not (args.marker or args.japanese))
    print("built:", BUILD / CUE)
