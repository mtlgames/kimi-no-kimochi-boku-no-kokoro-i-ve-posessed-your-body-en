"""English for the captions that are part of a movie's picture: gfx/movies.tsv, drawn over the movie while it plays.

    python -X utf8 tools/movie.py --check       every movie surveyed in docs/re/graphics.md has its lines here, in order,
                                                inside the movie, on screen long enough to read, and each fits its box
    python -X utf8 tools/movie.py               the same, and previews: work/gfx/movie/<movie>.png shows, per line, the
                                                frame before it, its first, middle and last frame and the frame after,
                                                before and after (needs ffmpeg)

gfx/movies.tsv columns:
  movie        path on the disc; empty = the movie of the row above
  first, last  the frames that show the Japanese caption, from the first faint trace to the last (counted from 0)
  cover        x,y,w,h holding all its strokes: `cover()` hides them, joining the rows above and below the rect
  box, style   as in gfx/*.tsv (tools/gfx.py)
  text, jp     English, and the caption it replaces

The movie file stays as it is: a new encoding would put the game's own footage into the patch (docs/decisions.md D19)."""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import gfx

ROOT = gfx.ROOT
TREE = ROOT / "work" / "disc" / "tree"
OUT = ROOT / "work" / "gfx" / "movie"
COLUMNS = ["movie", "first", "last", "cover", "box", "style", "text", "jp"]
SECTOR, FPS, WIDTH, HEIGHT = 2336, 15, 320, 240
LETTERS_PER_SECOND = 16


def rows():
    lines = (gfx.GFX / "movies.tsv").read_text(encoding="utf-8").splitlines()
    if lines[0].split("\t") != COLUMNS:
        raise ValueError(f"movies.tsv: columns must be {COLUMNS}")
    movie = None
    for n, line in enumerate(lines[1:], 2):
        row = dict(zip(COLUMNS, line.split("\t"), strict=True), line=n, group="movies")
        movie = row["movie"] = row["movie"] or movie
        yield {**row, "first": int(row["first"]), "last": int(row["last"])}


def frames(path):
    """Number of video frames in a STR of 2336-byte sectors (8 bytes of subheader, then the frame header)."""
    data = np.fromfile(path, np.uint8)
    heads = data[:len(data) // SECTOR * SECTOR].reshape(-1, SECTOR)[:, 8:20].copy().view("<u4")
    return int(heads[heads[:, 0] == 0x80010160, 2].max())


def cover(frame, rect):
    """Hide the caption: each column of the rect runs from the pixel above it to the pixel below it."""
    x, y, w, h = rect
    top, low = (frame[at, x:x + w].astype(np.float32) for at in (y - 1, y + h))
    t = (np.arange(1, h + 1, dtype=np.float32) / (h + 1))[:, None, None]
    frame[y:y + h, x:x + w] = (top * (1 - t) + low * t).round().astype(np.uint8)


def draw(frame, row):
    """The frame as the player should see it."""
    cover(frame, [int(v) for v in row["cover"].split(",")])
    style, size = gfx.resolve(row["style"])
    box = gfx.parse_box(row["box"])[0]
    gfx.draw_rgb(frame, gfx.text_mask(row, style, size, box), style, box)


def surveyed():
    """{movie: number of caption lines} from the rows of docs/re/graphics.md that name a .STR and are todo or done."""
    out = {}
    for line in (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        name = re.fullmatch(r"`([^`]+\.STR)`", cells[0])
        if name and cells[-1] in ("todo", "done"):
            out[name[1]] = int(re.search(r"(\d+) caption lines", line)[1])
    return out


def check(todo):
    problems, lengths, before = [], {}, {}
    for row in todo:
        movie, where = row["movie"], f"movies.tsv:{row['line']}"
        if movie not in lengths and (TREE / movie).exists():
            lengths[movie] = frames(TREE / movie)
        if not row["text"] or not row["jp"]:
            problems.append(f"{where}: no text")
        if row["first"] <= before.get(movie, -1) or row["last"] < row["first"]:
            problems.append(f"{where}: starts before the line above ends")
        before[movie] = row["last"]
        if row["last"] >= lengths.get(movie, 1 << 30):
            problems.append(f"{where}: the movie has {lengths[movie]} frames")
        seconds = (row["last"] - row["first"] + 1) / FPS
        if seconds < max(1, len(row["text"]) / LETTERS_PER_SECOND):
            problems.append(f"{where}: {len(row['text'])} letters in {seconds:.1f} s")
        x, y, w, h = (int(v) for v in row["cover"].split(","))
        if x < 0 or y < 1 or x + w > WIDTH or y + h >= HEIGHT:
            problems.append(f"{where}: the cover leaves the picture")
        style, size = gfx.resolve(row["style"])
        box = gfx.parse_box(row["box"])[0]
        if box[0] < 0 or box[1] < 0 or box[0] + box[2] > WIDTH or box[1] + box[3] > HEIGHT:
            problems.append(f"{where}: the box leaves the picture")
        mask = gfx.text_mask(row, style, size, box)
        if isinstance(mask, str):
            problems.append(f"{where}: {mask}")
    found = {movie: sum(r["movie"] == movie for r in todo) for movie in {r["movie"] for r in todo}}
    if found != surveyed():
        problems.append(f"lines per movie: the survey has {surveyed()}, movies.tsv {found}")
    return problems


def decode(path):
    """Every frame of the movie as an array; ffmpeg's demuxer wants raw 2352-byte sectors."""
    data = np.fromfile(path, np.uint8).reshape(-1, SECTOR)
    head = np.frombuffer(b"\x00" + b"\xff" * 10 + b"\x00\x00\x02\x00\x02", np.uint8)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "movie.str"
        np.concatenate([np.tile(head, (len(data), 1)), data], 1).tofile(raw)
        out = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "psxstr", "-i", str(raw), "-an", "-pix_fmt", "rgb24",
                              "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(-1, HEIGHT, WIDTH, 3)


def preview(todo):
    for movie in sorted({r["movie"] for r in todo}):
        film, sheet = decode(TREE / movie), []
        for row in (r for r in todo if r["movie"] == movie):
            strip = []
            first, last = row["first"], row["last"]
            for n in (first - 1, first, (first + last) // 2, last, last + 1):
                now = film[n].copy()
                if first <= n <= last:  # the outer two stay as filmed: no Japanese may be left on them
                    draw(now, row)
                elif any(r["first"] <= n <= r["last"] for r in todo if r["movie"] == movie):
                    draw(now, next(r for r in todo if r["movie"] == movie and r["first"] <= n <= r["last"]))
                strip.append(np.concatenate([film[n][140:], now[140:]]))
            sheet.append(np.concatenate(strip, 1))
        path = OUT / f"{Path(movie).stem}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.concatenate(sheet)).save(path)
        print(path.relative_to(ROOT))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    todo = list(rows())
    problems = check(todo)
    if not args.check and not problems:
        preview(todo)
    print("\n".join(problems + [f"{len(todo)} movie captions, {len(problems)} problems"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
