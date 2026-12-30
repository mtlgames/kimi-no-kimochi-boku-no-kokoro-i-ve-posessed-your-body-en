"""Are the choice boxes centred? Measures the margins of every row on every choice shot of the walk (tools/walk.py).

    python -X utf8 tools/centre.py

The margins may differ by 4 pixels, which is the difference between a narrow and a wide outer letter. inkbox.py can't do
this: the text stands on pictures, so ink here is a near-white pixel beside a near-black one (the letters' outline).
Exits 1 when a row is off, or a choice shot has no text."""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

WALK = Path(__file__).resolve().parents[1] / "work/qa/walk"
TOP, STEP, HIGH, ROWS, LIMIT = 23, 22, 18, 7, 4


def margins(shot):
    """[(row, left, right)] of the text rows of one shot."""
    pixels = np.asarray(Image.open(shot).convert("RGB")).astype(int)[:, :320]
    black, near = pixels.max(2) <= 24, np.zeros(pixels.shape[:2], bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(black, (dy, dx), (0, 1))
    ink = (pixels.min(2) >= 232) & near
    out = []
    for row in range(ROWS):
        band = ink[TOP + STEP * row:TOP + STEP * row + HIGH]
        if band.sum() >= 30:
            columns = np.flatnonzero(band.any(0))
            out.append((row, int(columns[0]), 319 - int(columns[-1])))
    return out


def main():
    rows, bad = 0, []
    for log in sorted(WALK.glob("*/log.txt")):
        for shot in re.findall(r"^BOX (c\d+) ", log.read_text(encoding="utf-8", errors="replace"), re.M):
            found = margins(log.parent / f"{shot}.png")
            rows += len(found)
            if not found:
                bad.append(f"{log.parent.name}/{shot}: no text")
            bad += [f"{log.parent.name}/{shot} row {row + 1}: margins {left} and {right}"
                    for row, left, right in found if abs(left - right) > LIMIT]
    print("\n".join([*bad, f"{rows} choice rows, {len(bad)} off centre"]))
    return 1 if bad or not rows else 0


if __name__ == "__main__":
    sys.exit(main())
