"""Put the opening movie's English lyrics (gfx/movies.tsv) into the EXE: line bitmaps drawn as tools/movie.py previews
them, and the code of tools/lyrics.asm. The blob is appended to the EXE and copied at startup to 64 KB of RAM the game
never touches (docs/re/exe.md)."""
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import gfx
import movie
from skill import SKILL  # noqa: F401  (keeps tools/ the import root for unpack)
from spc import require

ROOT = Path(__file__).resolve().parents[1]
RUN_AT, ROOM = 0x8011E000, 0x10000
LOAD, HEADER, STUB = 0x80010000, 0x800, 0x80043A5C
BOX = (16, 200, 288, 30)  # tools/lyrics.asm draws exactly this box
COVER = "0,201,320,28"


def layers(row):
    """(premultiplied grey, weight of the picture /256) of every pixel of the line's box."""
    style, size = gfx.resolve(row["style"])
    box = gfx.parse_box(row["box"])[0]
    require(tuple(box[:4]) == BOX and row["cover"] == COVER, f"movies.tsv:{row['line']}: tools/lyrics.asm has one box")
    mask = gfx.text_mask(row, style, size, box)
    require(not isinstance(mask, str), f"movies.tsv:{row['line']}: {mask}")
    shots = []
    for level in (0, 255):
        frame = np.full((movie.HEIGHT, movie.WIDTH, 3), level, np.uint8)
        gfx.draw_rgb(frame, mask, style, box)
        x, y, w, h = BOX
        shots.append(frame[y:y + h, x:x + w, 1].astype(np.int32))  # the line is grey: green stands for all three
    black, white = shots
    return black, np.clip((white - black) * 256 // 255, 0, 256)


def palette(pairs):
    """16 (grey, weight) entries for all pixels; entry 0 leaves the picture as it is."""
    points = pairs.astype(np.float64)
    centres = [np.array([0.0, 256.0])]
    for _ in range(15):  # start from the points farthest from what there is
        distance = np.min([((points - c) ** 2).sum(1) for c in centres], axis=0)
        centres.append(points[distance.argmax()])
    centres = np.array(centres)
    unique, count = np.unique(points, axis=0, return_counts=True)
    for _ in range(20):
        nearest = ((unique[:, None] - centres[None]) ** 2).sum(2).argmin(1)
        for i in range(1, 16):
            if (nearest == i).any():
                centres[i] = np.average(unique[nearest == i], axis=0, weights=count[nearest == i])
    return np.round(centres).astype(np.int32)


def data():
    rows = list(movie.rows())
    require(0 < len(rows) <= 16 and len({r["movie"] for r in rows}) == 1, "movies.tsv: one movie, up to 16 lines")
    drawn = [np.stack(layers(r), -1) for r in rows]
    table = palette(np.concatenate([d.reshape(-1, 2) for d in drawn]))
    out = bytearray()
    for r in rows:
        out += struct.pack("<2H", r["first"], r["last"])
    out += bytes(64 - len(out))
    out += bytes(table[:, 0].clip(0, 255).astype(np.uint8))
    out += table[:, 1].astype("<u2").tobytes()
    for d in drawn:
        index = ((d[:, :, None, :] - table[None, None]) ** 2).sum(-1).argmin(-1).astype(np.uint8)
        out += (index[:, 0::2] | index[:, 1::2] << 4).tobytes()
    return bytes(out), len(rows)


def install(exe):
    """The EXE with the blob appended and hooked."""
    size, = struct.unpack_from("<I", exe, 0x1C)
    require(size == len(exe) - HEADER, "unexpected EXE size")
    loaded_at = LOAD + size
    payload, lines = data()
    armips = next((ROOT / "tools" / "armips").glob("armips*"))
    blob_size = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "data.bin").write_bytes(payload)
        for _ in range(2):  # the stub needs the blob's size, which the first pass measures
            (tmp / "exe").write_bytes(exe)
            args = [str(armips), str(ROOT / "tools" / "lyrics.asm"), "-root", str(tmp)]
            for name, value in (("EXEFILE", "exe"), ("BLOBFILE", "blob.bin"), ("DATAFILE", "data.bin")):
                args += ["-strequ", name, value]
            for name, value in (("NLINES", lines), ("LOADED_AT", loaded_at), ("RUN_AT", RUN_AT),
                                ("BLOBSIZE", blob_size)):
                args += ["-equ", name, str(value)]
            subprocess.run(args, check=True)
            blob_size = (len((tmp / "blob.bin").read_bytes()) + 3) & ~3
        patched, blob = bytearray((tmp / "exe").read_bytes()), (tmp / "blob.bin").read_bytes()
    require(len(blob) <= ROOM, f"lyrics blob: {len(blob)} bytes, the free RAM holds {ROOM}")
    grown = blob.ljust(-(-len(blob) // 2048) * 2048, b"\0")
    struct.pack_into("<I", patched, 0x10, STUB)  # entry point
    struct.pack_into("<I", patched, 0x1C, size + len(grown))
    return patched + grown
