"""Contact sheets for visual QA from the walker's shots (tools/walk.py).

    python -X utf8 tools/qa_sheets.py [NAME ...]

work/qa/walk/<NAME>/b*.png and c*.png -> work/qa/tour/walk/<NAME>_sheet_<n>.png, the text part of nine frames at 2x.
A module's sheets are made again only when a shot is newer than they are. Flat (black) frames fail."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WALK, TOUR = ROOT / "work/qa/walk", ROOT / "work/qa/tour/walk"
BOTTOM = 184  # the seventh text row ends at 171; below are only the clock and the logo
W, H, COLS, PER = 640, 2 * BOTTOM, 3, 9


def sheet(shots, out):
    rows = (len(shots) + COLS - 1) // COLS
    page = Image.new("RGB", (COLS * (W + 4), rows * (H + 4)), (255, 0, 255))
    for i, shot in enumerate(shots):
        page.paste(shot.crop((0, 0, 320, BOTTOM)).resize((W, H), Image.NEAREST), (i % COLS * (W + 4), i // COLS * (H + 4)))
    page.save(out)


def sheets(folder):
    """(sheets made, [flat frames])"""
    shots = sorted([*folder.glob("b*.png"), *folder.glob("c*.png")])
    old = list(TOUR.glob(f"{folder.name}_sheet_*.png"))
    if not shots or old and min(p.stat().st_mtime for p in old) > max(p.stat().st_mtime for p in shots):
        return 0, []
    for p in old:
        p.unlink()
    images = [Image.open(p).convert("RGB") for p in shots]
    for n in range(0, len(images), PER):
        sheet(images[n:n + PER], TOUR / f"{folder.name}_sheet_{n // PER + 1:02d}.png")
    return (len(images) + PER - 1) // PER, [f"{folder.name}/{p.name}" for p, im in zip(shots, images)
                                            if all(lo == hi for lo, hi in im.getextrema())]


if __name__ == "__main__":
    TOUR.mkdir(parents=True, exist_ok=True)
    folders = [WALK / n for n in sys.argv[1:]] or sorted(p for p in WALK.iterdir() if (p / "done").exists())
    with ProcessPoolExecutor(4) as pool:
        made = list(pool.map(sheets, folders))
    flat = [f for _, fs in made for f in fs]
    print(f"{sum(n for n, _ in made)} new sheets, {len(list(TOUR.glob('*.png')))} in all; flat frames: {flat or 'none'}")
    sys.exit(1 if flat else 0)
