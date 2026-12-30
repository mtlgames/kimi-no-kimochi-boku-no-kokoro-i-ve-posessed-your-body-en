"""Redraw the game's Japanese graphics text in English: gfx/*.tsv + open-licence fonts -> replaced .TIM files.

    python -X utf8 tools/gfx.py [GROUP ..]        redraw; previews (Japanese | English) in work/gfx/out/GROUP/
    python -X utf8 tools/gfx.py --check           every "todo"/"done" row of docs/re/graphics.md has its images here,
                                                  every text fits its box, every image here is in the survey, and
                                                  the places the survey lists one by one really changed, no clear rect
                                                  cuts a glyph, nothing changed outside the rects and boxes

gfx/<group>.tsv columns:
  image   ARCHIVE/FILE.TIM or ARCHIVE/PACK.PAK/FILE.TIM; empty = the image of the row above;
          `IMAGE#NAME` = a second version of that image that only other pictures use (a mesh), never put on the disc
  erase   rects cleared before drawing, `MODE@x,y,w,h`, joined by `;`   (all of an image's rects first, then its texts)
            N        fill with palette index N (4/8bpp)
            #rrggbb  fill with a colour
            kA,B>N   keep palette indices A, B; everything else in the rect becomes N
            xC / yR  repeat column C / row R of the image across the rect
            tX,Y,W,H tile that patch, mirrored, over the rect (`tX,Y,W,H,IMAGE`: from another original, RGB images)
            mX,Y     copy the original pixels from X,Y (moves a piece of art)
            fNAME    copy the same rect from another image
            ink      inpaint the dark lettering inside the rect (`inklight`: light; `inkgrey`: faint and colourless)
            dark90+2 inpaint the pixels darker than 90, grown by 2 px; also light200+2, red60+2, blue60+2 (redder or
                     bluer than the other channels by that much)
            closeN   remove dark strokes up to N px wide (morphological closing: keeps soft shading)
            rowsN+G  the same for a face shaded from top to bottom: each row's own middle colour
            flatN+G  a sign's plain face: fit a smooth colour gradient to the rect and put it wherever the picture is
                     more than N levels away from it, grown by G px (RGB images; the face must fill over half the rect)
            view     take over what the English version of another picture changed in this rect: thumbnails and other
                     cuts of the same art (gfx/sources.tsv has the picture and its place). Whatever stands in front
                     of it here stays; viewN = how far the two originals may differ (default 60)
            pageNAME+G  the same for a page lying in the picture, bent as mesh NAME of gfx/meshes.tsv says: what the
                     English version of the flat page changed, grown by G px and shaded like the page here
            carry    the same as view for an ending card, whose picture fades out (its first line in gfx/sources.tsv)
            keep     put the original back after the texts are drawn (something in front of the sign)
            art      ending cards: put the artwork under the caption back (gfx/sources.tsv); one rect per line of
                     the caption, all in one cell; artN counts strokes darker than N (default 24; 256 = all)
          A rect may also be a polygon, `x1,y1,x2,y2,x3,y3,..`: only the pixels inside it change.
  box     x,y,w,h[,l|c|r[,t|m|b]] where the text goes (default c,m), or the four corners of a sign seen at an angle,
          `x1,y1,x2,y2,x3,y3,x4,y4[,l|c|r[,t|m|b]]` from the text's top left clockwise
  style   a key of gfx/styles.json; `name:SIZE` overrides its size, `name^ANGLE` turns the text (degrees, positive =
          counter-clockwise; at 90 and -90 the box is the turned box, else the text must fit before it is turned)
  text    English; `|` breaks a line; empty = only erase
  jp      the Japanese it replaces (for the reader and the reviewer)

Styles: font (path under fonts/), size, axes (variable fonts), mono (1-bit rendering at the pixel grid), fill (palette
index, `#rrggbb`, or [[row, index], ..] by row from the box top), rings (outlines from the letter outwards, 1 px each),
aa (palette index between fill and ring, for smooth edges; not with mono),
glow [colour, radius] (RGB images), emboss [colour, dx, dy] (RGB images: the lit edge of letters pressed into a surface),
lead (line pitch), stagger (px each line steps right), rotate (degrees), embolden (px), path ([[x, y], ..]:
one line follows that curve through the image), narrow
(smallest x scale allowed to make a line fit, default 1)."""
import argparse
import functools
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import extract
import tim

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
OUT = ROOT / "work" / "gfx" / "out"
COLUMNS = ["image", "erase", "box", "style", "text", "jp"]
SS = 4


def rows(group):
    lines = (GFX / f"{group}.tsv").read_text(encoding="utf-8").splitlines()
    if lines[0].split("\t") != COLUMNS:
        raise ValueError(f"{group}.tsv: columns must be {COLUMNS}")
    image = None
    for n, line in enumerate(lines[1:], 2):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        cells += [""] * (len(COLUMNS) - len(cells))
        row = dict(zip(COLUMNS, cells, strict=True), line=n, group=group)
        image = row["image"] = row["image"] or image
        yield row


def groups():
    return sorted(p.stem for p in GFX.glob("*.tsv") if p.stem not in ("sources", "meshes", "movies", "neighbours"))


@functools.cache
def styles():
    return json.loads((GFX / "styles.json").read_text(encoding="utf-8"))


@functools.cache
def font(path, size, axes):
    f = ImageFont.truetype(str(ROOT / "fonts" / path), size)
    if axes:
        f.set_variation_by_axes(list(axes))
    return f


def rgb_of(colour):
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)


class Source:
    """The original disc's images, by the names used in gfx/*.tsv."""

    def __init__(self, tree):
        self.tree = Path(tree)

    @functools.cached_property
    def archives(self):
        return {}

    @functools.cached_property
    def english(self):
        return {}

    def archive(self, name):
        if name not in self.archives:
            self.archives[name] = extract.members(self.tree / f"{name}.NFP")
        return self.archives[name]

    @functools.lru_cache(None)
    def raw(self, image):
        parts = image.partition("#")[0].split("/")
        data = self.archive(parts[0])[parts[1]]
        return tim.pak_entries(data)[parts[2]] if len(parts) == 3 else data

    def tim(self, image):
        return tim.Tim(self.raw(image))

    def palette(self, image):
        """The palette the game shows a 4bpp sheet with, for previews and colours (gfx/palettes in styles.json)."""
        name = styles().get("palettes", {}).get(image)
        if not name:
            return None
        path, row = name.split(":")
        return tim.Tim(self.raw(path)).pixels.ravel()[16 * int(row):16 * int(row) + 16]


def line_mask(text, st, size):
    """Coverage (0..1) of one line of text, cropped to its advance width; the baseline row; the narrowing it can take."""
    axes = tuple(st.get("axes", ())) or None
    if st.get("mono"):
        f, k = font(st["font"], size, axes), 1
    else:
        f, k = font(st["font"], size * SS, axes), SS
    asc, desc = f.getmetrics()
    w = int(np.ceil(f.getlength(text))) + 8 * k
    h = -(-(asc + desc + 4 * k) // k) * k
    w = -(-w // k) * k
    im = Image.new("1" if k == 1 else "L", (w, h))
    d = ImageDraw.Draw(im)
    if k == 1:
        d.fontmode = "1"
    d.text((4 * k, 2 * k), text, 1 if k == 1 else 255, f)
    a = np.array(im).astype(np.float32) / (1 if k == 1 else 255)
    cols = np.flatnonzero(a.any(0))
    lo, hi = (cols[0] // k, cols[-1] // k + 1) if len(cols) else (0, 1)
    return a[:, lo * k:hi * k], k


def along(row, st, size, box):
    """Coverage of one line set along the curve `path` (image coordinates of the middle of the capitals)."""
    x, y, w, h = box[:4]
    px, py = np.array(st["path"], float).T
    t = np.r_[0, np.cumsum(np.hypot(np.diff(px), np.diff(py)))]
    s = np.arange(0, t[-1], .5)
    curve = np.stack([cv2.GaussianBlur(np.interp(s, t, v).astype(np.float32)[None], (0, 0), 16)[0] for v in (px, py)], 1)
    step = np.gradient(curve, axis=0)
    step /= np.linalg.norm(step, axis=1, keepdims=True)
    width = int(t[-1])
    flat = text_mask(row, {k: v for k, v in st.items() if k != "path"}, size, [0, 0, width - 12, h, "c", "m"])
    if isinstance(flat, str):
        return flat
    flat = np.pad(flat, ((0, 0), (6, 6)))
    yy, xx = np.mgrid[y:y + h, x:x + w].astype(np.float32)
    points = np.stack([xx, yy], 2).reshape(-1, 2)
    near = np.concatenate([((part[:, None] - curve[None]) ** 2).sum(2).argmin(1) for part in np.array_split(points, 32)])
    off = points - curve[near]
    side = step[near, 0] * off[:, 1] - step[near, 1] * off[:, 0]
    ahead = (step[near] * off).sum(1)
    u, v = (near / 2 + ahead).reshape(h, w), (side + h / 2).reshape(h, w)
    return cv2.remap(flat, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)


def text_mask(row, st, size, box):
    """Coverage map of the whole box, or an error string when the text does not fit."""
    if "path" in st:
        return along(row, st, size, box)
    x, y, w, h = box[:4]
    if abs(st.get("rotate", 0)) == 90:
        flat = text_mask(row, {**st, "rotate": 0}, size, [y, x, h, w, *box[4:]])
        return flat if isinstance(flat, str) else np.rot90(flat, 1 if st["rotate"] > 0 else -1).copy()
    ha, va = box[4], box[5]
    lines = row["text"].split("|")
    pad = len(st.get("rings", ())) + (st["glow"][1] if "glow" in st else 0)
    lead = st.get("lead", round(size * 1.1))
    f = font(st["font"], size, tuple(st.get("axes", ())) or None)
    asc, desc = f.getmetrics()
    top_ink = asc - f.getbbox("H", anchor="ls")[3] + f.getbbox("H", anchor="ls")[1]
    cap = -f.getbbox("H", anchor="ls")[1]
    low = f.getbbox("gjpqy,", anchor="ls")[3] if re.search("[gjpqy,;Q]", lines[-1]) else 0
    block = cap + lead * (len(lines) - 1) + low
    step = st.get("stagger", 0)
    if block + 2 * pad > h:
        return f"{block + 2 * pad} px high, the box is {h}"
    middle = max(pad, min((h - block + low) // 2, h - pad - block))  # by the capitals, so neighbours share a baseline
    y0 = {"t": pad, "m": middle, "b": h - pad - block}[va]
    out = np.zeros((h, w), np.float32)
    for i, text in enumerate(lines):
        a, k = line_mask(text, st, size)
        width = a.shape[1] / k
        room = w - 2 * pad - (step * (len(lines) - 1) if step else 0)
        if width > room:
            if width * st.get("narrow", 1) > room:
                return f"{text!r} is {width:.0f} px wide, the box takes {room} (narrow {room / width:.2f})"
            width = room
        a = cv2.resize(a, (int(width), a.shape[0] // k), interpolation=cv2.INTER_AREA)
        if st.get("mono") or "aa" not in st and isinstance(st["fill"], (int, list)):
            a = (a > .45).astype(np.float32)
        lx = {"l": pad, "c": (w - a.shape[1]) // 2, "r": w - pad - a.shape[1]}[ha]
        if step:
            lx = pad + step * i
        ly = y0 + i * lead - 2 - top_ink
        sy, sx = max(0, -ly), max(0, -lx)
        part = a[sy:h - ly, sx:w - lx]
        ty, tx = max(0, ly), max(0, lx)
        out[ty:ty + part.shape[0], tx:tx + part.shape[1]] = np.maximum(
            out[ty:ty + part.shape[0], tx:tx + part.shape[1]], part)
    if st.get("embolden"):
        out = cv2.dilate(out, KERNEL, iterations=st["embolden"])
    if st.get("rotate"):
        m =cv2.getRotationMatrix2D((w / 2, h / 2), st["rotate"], 1)
        out = cv2.warpAffine(out, m, (w, h), flags=cv2.INTER_CUBIC).clip(0, 1)
    return out


def parse_box(text):
    """([x, y, w, h, halign, valign], None) or, for four corners, (their bounding box.., the 4x2 corners)."""
    parts = text.split(",")
    n = 8 if len(parts) >= 8 else 4
    nums = [int(v) for v in parts[:n]]
    align = [(parts[n:] + ["c"])[0] or "c", (parts[n + 1:] + ["m"])[0]]
    if n == 4:
        return nums + align, None
    quad = np.array(nums).reshape(4, 2)
    (x0, y0), (x1, y1) = quad.min(0), quad.max(0)
    return [int(x0), int(y0), int(x1 - x0) + 1, int(y1 - y0) + 1, *align], quad


def quad_mask(row, st, size, box, quad):
    """Coverage of the bounding box of `quad` for a text laid out flat and then seen as that sign."""
    side = np.linalg.norm(quad - np.roll(quad, -1, 0), axis=1)
    w, h = round((side[0] + side[2]) / 2), round((side[1] + side[3]) / 2)
    big = {**st, "lead": SS * st.get("lead", round(size * 1.1)), "rings": list(st.get("rings", ())) * SS,
           "embolden": SS * st.get("embolden", 0)}
    if "glow" in st:
        big["glow"] = [st["glow"][0], st["glow"][1] * SS]
    flat = text_mask(row, big, size * SS, [0, 0, w * SS, h * SS, *box[4:]])
    if isinstance(flat, str):
        return f"{flat} (pixels / {SS})"
    corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]) * SS
    m = cv2.getPerspectiveTransform(corners, np.float32(quad - np.array(box[:2])) * SS)
    big = cv2.warpPerspective(flat, m, (box[2] * SS, box[3] * SS), flags=cv2.INTER_LINEAR)
    return cv2.resize(big, (box[2], box[3]), interpolation=cv2.INTER_AREA).clip(0, 1)


KERNEL = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
FULL = np.ones((3, 3), np.uint8)


def draw_indexed(px, cover, st, box):
    x, y, w, h = box[:4]
    view = px[y:y + h, x:x + w]
    core = (cover > (.62 if "aa" in st else .5)).astype(np.uint8)
    edge = (cover > .3).astype(np.uint8) & ~core & 1 if "aa" in st else np.zeros_like(core)
    grown, layers = core | edge, [(edge, st.get("aa", 0))]
    for index in st.get("rings", ()):
        bigger = cv2.dilate(grown, FULL if st.get("square", True) else KERNEL)
        layers.append((bigger & ~grown & 1, index))
        grown = bigger
    for mask, index in layers:
        view[mask > 0] = index
    fill = st["fill"]
    if isinstance(fill, int):
        view[core > 0] = fill
    else:
        for (top, index), (bottom, _) in zip(fill, fill[1:] + [[h, 0]]):
            part = view[top:bottom]
            part[core[top:bottom] > 0] = index


def draw_rgb(img, cover, st, box):
    x, y, w, h = box[:4]
    view = img[y:y + h, x:x + w].astype(np.float32)

    def blend(alpha, colour):
        view[:] = view * (1 - alpha[..., None]) + rgb_of(colour).astype(np.float32) * alpha[..., None]

    if "glow" in st:
        colour, radius = st["glow"]
        size = 2 * radius + 1
        disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
        soft = cv2.GaussianBlur(cv2.dilate(cover, disc), (0, 0), max(.6, radius / 3))
        blend(np.clip(soft * st.get("strength", 1), 0, 1), colour)
    grown, layers = cover, []
    for colour in st.get("rings", ()):
        grown = cv2.dilate(grown, FULL)
        layers.append((grown, colour))
    for alpha, colour in reversed(layers):
        blend(alpha, colour)
    if "emboss" in st:
        colour, dx, dy = st["emboss"]
        blend(cv2.warpAffine(cover, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h)), colour)
    fill = st["fill"]
    blend(cover * st.get("opacity", 1), fill)
    img[y:y + h, x:x + w] = view.round().clip(0, 255).astype(np.uint8)


def ink_mask(rgb, kind=""):
    """Lettering strokes: much darker (`light`: lighter) than their surroundings; `grey`: only colourless ones."""
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    hat = cv2.morphologyEx(grey, cv2.MORPH_TOPHAT if kind == "light" else cv2.MORPH_BLACKHAT, k)
    if kind == "grey":
        plain = rgb.max(2).astype(int) - rgb.min(2) < 34
        return cv2.dilate(((hat > 13) & plain).astype(np.uint8), FULL, iterations=2)
    return cv2.dilate((hat > 24).astype(np.uint8), FULL, iterations=2)


def colour_mask(rgb, mode):
    """Pixels of one kind, grown by N px: darkL+N below level L, lightL+N above it, redL+N / blueL+N that much redder or
    bluer than the other channels."""
    kind, level, grow = re.fullmatch(r"([a-z]+)(\d+)\+(\d+)", mode).groups()
    r, g, b = (rgb[..., c].astype(int) for c in range(3))
    value = {"dark": 255 - rgb.max(2).astype(int), "light": rgb.min(2).astype(int), "red": r - np.maximum(g, b),
             "blue": b - np.maximum(r, g)}[kind]
    mask = (value > (255 - int(level) if kind == "dark" else int(level))).astype(np.uint8)
    return cv2.dilate(mask, FULL, iterations=int(grow))


def caption_mask(rgb, dark=24):
    """The captions of the ending cards: strokes up to 4 px wide, black (a few fade to grey), with their white halo."""
    if dark > 255:
        return np.ones(rgb.shape[:2], np.uint8)
    core = (rgb.max(2) < dark).astype(np.uint8)
    blobs = cv2.dilate(cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), np.ones((5, 5), np.uint8))
    return core & (1 - blobs)


@functools.cache
def art_sources():
    out = {}
    for line in (GFX / "sources.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        image, source, *matrix = line.split("\t")
        out.setdefault(image, []).append((source, np.array([float(v) for v in matrix]).reshape(2, 3)))
    return out


def restore_art(rgb, image, source, lines):
    """Put back the artwork under a caption. Each listed picture is moved into place and fitted to the card's colours in a
    window around every pixel (the cards fade to white and are tinted); where none fits, inpaint. `lines` are the rects
    of the caption's lines: black strokes outside them belong to the picture."""
    core = np.zeros(rgb.shape[:2], np.uint8)
    for (x, y, w, h), dark in lines:
        core[y:y + h, x:x + w] |= caption_mask(rgb, dark)[y:y + h, x:x + w]
    mask = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    keep = (1 - mask).astype(np.float32)
    target = rgb.astype(np.float32)
    best = np.full(mask.shape, np.inf, np.float32)
    art = cv2.inpaint(rgb, mask, 4, cv2.INPAINT_TELEA).astype(np.float32)
    art = np.where(mask[..., None] > 0, cv2.GaussianBlur(art, (0, 0), 1.2), art)

    def mean(a):
        return cv2.boxFilter(a, -1, (31, 31), normalize=False)

    for name, matrix in art_sources().get(image, ()):
        t = source.tim(name)
        src = t.rgb().astype(np.float32)
        solid = np.ones(src.shape[:2], np.float32)
        if t.depth == 8:
            solid = (t.palettes[0][t.pixels] != 0).astype(np.float32)
        size = (rgb.shape[1], rgb.shape[0])
        src = cv2.warpAffine(src, matrix, size, flags=cv2.INTER_AREA if matrix[0, 0] < 1 else cv2.INTER_CUBIC)
        solid = (cv2.warpAffine(solid, matrix, size) > .99).astype(np.float32)
        weight = keep * solid
        n = mean(weight) + 1e-3
        ms = np.dstack([mean(src[..., c] * weight) / n for c in range(3)])
        mt = np.dstack([mean(target[..., c] * weight) / n for c in range(3)])
        var = np.dstack([mean(src[..., c] ** 2 * weight) / n for c in range(3)]) - ms ** 2
        cov = np.dstack([mean(src[..., c] * target[..., c] * weight) / n for c in range(3)]) - ms * mt
        gain = (cov.sum(2) / (var.sum(2) + 60))[..., None].clip(0, 1.3)
        fit = gain * (src - ms) + mt
        error = np.dstack([mean((fit[..., c] - target[..., c]) ** 2 * weight) / n for c in range(3)]).sum(2)
        plain = np.dstack([mean((target[..., c] - mt[..., c]) ** 2 * weight) / n for c in range(3)]).sum(2)
        use = (solid > 0) & (n > 60) & (error < best) & ((error < .45 * plain) | (error < 250))
        art[use] = fit[use]
        best[use] = error[use]
    soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), .8)[..., None].clip(0, 1)
    soft = np.maximum(soft, mask[..., None])
    return (target * (1 - soft) + art * soft).round().clip(0, 255).astype(np.uint8)


def flat_face(rgb, inside, level, grow):
    """The face of a sign without its lettering: a colour gradient fitted to `inside`, its outliers left out."""
    yy, xx = np.nonzero(inside)
    x, y = (xx - xx.mean()) / 50, (yy - yy.mean()) / 50
    terms = np.stack([np.ones_like(x), x, y], 1)
    colours = rgb[yy, xx].astype(np.float64)
    off = np.abs(colours - np.median(colours, 0)).max(1)
    for _ in range(12):
        good = off <= max(np.quantile(off, .5), 4)
        fit = terms @ np.linalg.lstsq(terms[good], colours[good], rcond=None)[0]
        off = np.abs(colours - fit).max(1)
    mask = np.zeros(inside.shape, np.uint8)
    mask[yy, xx] = off > level
    mask = cv2.dilate(mask, FULL, iterations=grow)[yy, xx] > 0
    rgb[yy[mask], xx[mask]] = fit[mask].round().clip(0, 255)


def row_face(rgb, inside, level, grow):
    """The same for a face shaded from top to bottom: each row's own middle colour, smoothed over its neighbours."""
    ys = np.flatnonzero(inside.any(1))
    fit = np.array([np.median(rgb[y][inside[y] > 0], 0) for y in ys])
    fit = np.array([np.median(fit[max(i - 4, 0):i + 5], 0) for i in range(len(ys))])
    whole = np.zeros(rgb.shape, np.float64)
    whole[ys] = fit[:, None]
    mask = ((np.abs(rgb - whole).max(2) > level) & (inside > 0)).astype(np.uint8)
    mask = (cv2.dilate(mask, FULL, iterations=grow) > 0) & (inside > 0)
    rgb[mask] = whole[mask].round().clip(0, 255)


def view(rgb, image, source, area, limit):
    """Carry the changes of another picture's English version over to this cut of the same art."""
    for name, matrix in art_sources()[image]:
        size = (rgb.shape[1], rgb.shape[0])
        flags = cv2.INTER_AREA if matrix[0, 0] == 1 else cv2.INTER_CUBIC

        def cut(a):
            a = a.astype(np.float32)
            if matrix[0, 0] < 1:
                a = cv2.GaussianBlur(a, (0, 0), .4 / matrix[0, 0])
            return cv2.warpAffine(a, matrix, size, flags=flags)

        old, new = cut(source.tim(name).rgb()), cut(english(name, source))
        changed = cv2.dilate((np.abs(new - old).max(2) > 6).astype(np.uint8), FULL)
        off = cv2.blur(np.abs(old - rgb).max(2), (3, 3))
        use = np.zeros(changed.shape, bool)
        use[area] = (changed[area] > 0) & (off[area] < limit)
        rgb[use] = new[use].round().clip(0, 255)


@functools.cache
def meshes():
    """gfx/meshes.tsv: {mesh: (source picture, its points, the same points on the page that shows it)}."""
    out = {}
    for line in (GFX / "meshes.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name, image, *point = line.split("\t")
        out.setdefault(name, (image, []))[1].append([float(v) for v in point])
    return {name: (image, np.array(p)[:, :2], np.array(p)[:, 2:]) for name, (image, p) in out.items()}


def spline(at, value, where):
    """Thin-plate spline through value[i] at at[i], evaluated at the points `where`."""
    def bend(a, b):
        r2 = ((a[:, None] - b[None]) ** 2).sum(2)
        return np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-12)), 0)

    n, flat = len(at), np.c_[np.ones(len(at)), at]
    w = np.linalg.solve(np.block([[bend(at, at), flat], [flat.T, np.zeros((3, 3))]]), np.r_[value, np.zeros((3, 2))])
    return bend(where, at) @ w[:n] + np.c_[np.ones(len(where)), where] @ w[n:]


def page(rgb, source, area, inside, name, grow):
    """A page seen lying in the picture: take over what the English version of the flat page changed, bent the same way
    and shaded like the page (its colour against the flat page's, away from the lettering)."""
    image, flat, bent = meshes()[name]
    h, w = inside[area].shape
    yy, xx = np.mgrid[:h * SS, :w * SS]
    points = np.stack([area[1].start + (xx.ravel() + .5) / SS - .5, area[0].start + (yy.ravel() + .5) / SS - .5], 1)
    where = spline(bent, flat, points).reshape(h * SS, w * SS, 2).astype(np.float32)

    def cut(a):
        a = cv2.remap(a, where[..., 0], where[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)

    first, last = source.tim(image).rgb(), english(image, source)
    changed = cut(((np.abs(last.astype(int) - first).max(2) > 24) * 255).astype(np.uint8)) > 40
    changed = cv2.dilate(changed.astype(np.uint8), FULL, iterations=grow) & inside[area]
    old, new, now = cut(first), cut(last), rgb[area].astype(np.float32)
    plain = ((changed == 0) & (inside[area] > 0)).astype(np.float32)[..., None]

    def mean(a):
        return cv2.GaussianBlur(a * plain, (0, 0), 5)

    shade = ((mean(now) + 1).mean(2) / (mean(old) + 1).mean(2)).clip(.5, 1.05)[..., None]
    soft = cv2.GaussianBlur(changed.astype(np.float32), (0, 0), .6)[..., None] * inside[area][..., None]
    rgb[area] = (now * (1 - soft) + new * shade * soft).round().clip(0, 255)


def carry(rgb, image, source, area, lettering):
    """Like `view` for an ending card, whose picture fades out: the changes are faded like the art around them."""
    name, matrix = art_sources()[image][0]
    size = (rgb.shape[1], rgb.shape[0])
    old, new = (cv2.warpAffine(a.astype(np.float32), matrix, size) for a in (source.tim(name).rgb(), english(name, source)))
    now = rgb.astype(np.float32)
    changed = cv2.dilate((np.abs(new - old).max(2) > 6).astype(np.uint8), FULL)
    weight = (1 - lettering).astype(np.float32)

    def mean(a):
        return cv2.boxFilter(a * weight, -1, (15, 15), normalize=False) / n

    n = cv2.boxFilter(weight, -1, (15, 15), normalize=False) + 1e-3
    mo, mn = (np.dstack([mean(a[..., c]) for c in range(3)]) for a in (old, now))
    var = sum(mean(old[..., c] ** 2) for c in range(3)) - (mo ** 2).sum(2)
    cov = sum(mean(old[..., c] * now[..., c]) for c in range(3)) - (mo * mn).sum(2)
    fit = (cov / (var + 30)).clip(0, 1)[..., None] * (new - mo) + mn
    use = np.zeros(changed.shape, bool)
    use[area] = changed[area] > 0
    rgb[use] = fit[use].round().clip(0, 255)


def english(image, source):
    """The redrawn picture `image`, in RGB."""
    if image not in source.english:
        todo = [row for group in groups() for row in rows(group) if row["image"] == image]
        source.english[image] = tim.Tim(redraw(image, todo, source, [])).rgb()
    return source.english[image]


def nearest(palette, colours):
    """Palette index closest to each colour, skipping transparent black."""
    pal = tim.to_rgb(palette).astype(np.int32)
    usable = np.flatnonzero(np.asarray(palette) != 0)
    d = ((colours[:, None].astype(np.int32) - pal[usable][None]) ** 2 * np.array([3, 6, 1])).sum(2)
    return usable[d.argmin(1)]


def erase(state, spec, image, source):
    art, faded = [], []
    for part in filter(None, spec.split(";")):
        mode, rect = part.split("@")
        nums = [int(v) for v in rect.split(",")]
        px = state["px"]
        inside = np.zeros(px.shape[:2], np.uint8)
        if len(nums) == 4:
            x, y, w, h = nums
            inside[y:y + h, x:x + w] = 1
        else:
            corners = np.array(nums, np.int32).reshape(-1, 2)
            x, y, w, h = cv2.boundingRect(corners)
            cv2.fillPoly(inside, [corners], 1)
        area = np.s_[y:y + h, x:x + w]
        whole = px.copy()
        if mode == "keep":
            state["keep"] |= inside
        elif re.fullmatch(r"flat\d+\+\d", mode):
            flat_face(px, inside, *(int(v) for v in mode[4:].split("+")))
        elif re.fullmatch(r"rows\d+\+\d", mode):
            row_face(px, inside, *(int(v) for v in mode[4:].split("+")))
        elif mode.startswith("page"):
            name, grow = mode[4:].split("+")
            page(px, source, area, inside, name, int(grow))
        elif mode == "carry":
            faded.append(area)
        elif mode.startswith("view"):
            view(px, image, source, area, int(mode[4:] or 60))
        elif re.fullmatch(r"\d+", mode):
            px[area] = int(mode)
        elif mode[0] == "k":
            keep, paper = mode[1:].split(">")
            px[area] = np.where(np.isin(px[area], [int(v) for v in keep.split(",")]), px[area], int(paper))
        elif mode[0] == "x":
            px[area] = px[y:y + h, int(mode[1:])][:, None].copy()
        elif mode[0] == "y":
            px[area] = px[int(mode[1:]), x:x + w][None].copy()
        elif mode[0] == "t" and mode != "text":
            tx, ty, tw, th, *other = mode[1:].split(",")
            tx, ty, tw, th = (int(v) for v in (tx, ty, tw, th))
            patch = (source.tim(other[0]).rgb() if other else px)[ty:ty + th, tx:tx + tw]
            patch = np.concatenate([patch, patch[:, ::-1]], 1)
            patch = np.concatenate([patch, patch[::-1]], 0)
            reps = (-(-h // patch.shape[0]), -(-w // patch.shape[1])) + (1,) * (px.ndim - 2)
            px[area] = np.tile(patch, reps)[:h, :w]
        elif mode[0] == "m":
            ox, oy = (int(v) for v in mode[1:].split(","))
            first = source.tim(image)
            px[area] = (first.rgb() if state["rgb"] else first.pixels)[oy:oy + h, ox:ox + w]
        elif mode[0] == "f":
            px[area] = source.tim(mode[1:]).pixels[area] if not state["rgb"] else source.tim(mode[1:]).rgb()[area]
        elif mode[0] == "#":
            px[area] = rgb_of(mode)
        elif re.match("ink|dark|light|red|blue", mode):
            mask = np.zeros(px.shape[:2], np.uint8)
            mask[area] = ink_mask(px[area].copy(), mode[3:]) if mode.startswith("ink") \
                else colour_mask(px[area].copy(), mode)
            px[:] = cv2.inpaint(px, mask, 3, cv2.INPAINT_TELEA)
        elif mode.startswith("close"):
            px[area] = cv2.morphologyEx(px[area].copy(), cv2.MORPH_CLOSE, cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE, (int(mode[5:]),) * 2))
        elif mode.startswith("art"):
            art.append(((x, y, w, h), int(mode[3:] or 24)))
        else:
            raise ValueError(f"unknown erase mode {mode!r}")
        if len(nums) != 4:
            px[inside == 0] = whole[inside == 0]
    lettering = np.zeros(state["px"].shape[:2], np.uint8)
    if art:
        before = state["px"].copy()
        state["px"][:] = restore_art(before, image, source, art)
        lettering = (before != state["px"]).any(-1).astype(np.uint8)
    for area in faded:
        carry(state["px"], image, source, area, lettering)


def redraw(image, todo, source, problems):
    """The English .TIM bytes of one image."""
    t = source.tim(image)
    text_styles = [resolve(r["style"]) for r in todo if r["text"]]
    colour = t.depth != 4 and not any(isinstance(s["fill"], int) for s, _ in text_styles)
    state = {"rgb": colour, "px": t.rgb().copy() if colour else t.pixels}
    before = state["px"].copy()
    state["keep"] = np.zeros(before.shape[:2], np.uint8)
    for row in todo:
        erase(state, row["erase"], image, source)
    for row in todo:
        if not row["text"]:
            continue
        st, size = resolve(row["style"])
        box, quad = parse_box(row["box"])
        x, y, w, h = box[:4]
        inside = min(x, y) >= 0 and y + h <= before.shape[0] and x + w <= before.shape[1]
        cover = "the box leaves the image" if not inside else text_mask(row, st, size, box) if quad is None \
            else quad_mask(row, st, size, box, quad)
        if isinstance(cover, str):
            problems.append(f"{row['group']}.tsv:{row['line']} {image}: {cover}")
            continue
        (draw_rgb if colour else draw_indexed)(state["px"], cover, st, box)
    state["px"][state["keep"] > 0] = before[state["keep"] > 0]
    if colour:
        changed = (state["px"] != before).any(-1)
        new = state["px"][changed]
        if t.depth == 16:
            t.pixels[changed] = tim.to_u16(new) | (t.pixels[changed] & 0x8000)
        elif len(new):
            t.pixels[changed] = nearest(t.palettes[0], new)
    return t.to_bytes()


def resolve(name):
    name, _, angle = name.partition("^")
    base, _, size = name.partition(":")
    st = styles()[base]
    if angle:
        st = {**st, "rotate": float(angle)}
    return st,float(size) if "." in size else int(size or st["size"])


def redrawn(source, names=None, problems=None):
    """{image: new bytes} for the groups (all by default)."""
    problems = [] if problems is None else problems
    out = {}
    for group in names or groups():
        by_image = {}
        for row in rows(group):
            by_image.setdefault(row["image"], []).append(row)
        for image, todo in by_image.items():
            if image in out:
                problems.append(f"{image} is drawn by two groups")
            data = redraw(image, todo, source, problems)
            if "#" not in image:
                out[image] = data
    return out


def replace(members, archive, images):
    """Swap the redrawn images of one archive into its {name: bytes} members."""
    packs = {}
    for image, data in images.items():
        parts = image.split("/")
        if parts[0] != archive:
            continue
        if len(parts) == 3:
            packs.setdefault(parts[1], {})[parts[2]] = data
        else:
            members[parts[1]] = data
    for pack, new in packs.items():
        members[pack] = tim.pak_replace(bytes(members[pack]), new)


def survey():
    """Image names of the rows of docs/re/graphics.md that hold Japanese text (status todo or done)."""
    out = set()
    for line in (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[-1] not in ("todo", "done") or cells[0].endswith(".STR`"):  # movies: tools/movie.py
            continue
        where = re.findall(r"`([^`]+)`", cells[0])
        prefix = where[0].split(".")[0] + ("/" + where[1] if len(where) > 1 and where[1].endswith(".PAK") else "")
        names = re.findall(r"`([^`]+)`", cells[0] + " " + cells[1])
        names = [n for n in names if not n.endswith((".NFP", ".PAK"))]
        span = ".." in cells[0] + cells[1]
        if span and len(names) == 2:
            a, b = names
            stem = re.match(r"(.*?)(\d+)\.TIM", a)
            last = int(re.search(r"(\d+)\.TIM", b).group(1))
            names = [f"{stem[1]}{n:0{len(stem[2])}d}.TIM" for n in range(int(stem[2]), last + 1)]
        full = [n if n.endswith(".TIM") else n + ".TIM" for n in names]
        stem = full[0].rsplit("_", 1)[0] if full else ""
        out |= {f"{prefix}/{n if '_' in n or len(n) > 7 else stem + '_' + n}" for n in full}
    return out


def places():
    """[(image, x, y, w, h)]: the places the survey lists one by one (its second column is a rect)."""
    out = []
    for line in (ROOT / "docs" / "re" / "graphics.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) > 3 and re.fullmatch(r"\d+(,\d+){3}", cells[1]):
            archive, name = re.findall(r"`([^`]+)`", cells[0])
            out.append((f"{archive.split('.')[0]}/{name}", *(int(v) for v in cells[1].split(","))))
    return out


def rects(row):
    """[(mode, x, y, w, h)] of a row's erase column; a polygon gives its bounds."""
    out = []
    for part in filter(None, row["erase"].split(";")):
        mode, rect = part.split("@")
        nums = [int(v) for v in rect.split(",")]
        out.append((mode, *(nums if len(nums) == 4 else cv2.boundingRect(np.array(nums, np.int32).reshape(-1, 2)))))
    return out


def loose_ends(old, new, clears):
    """The plain clear rects whose original strokes go on past the edge and are still there: a glyph cut in half, or a
    neighbour that touches it (`clears`: rects() of the whole image; pixels are palette indices)."""
    out = []
    for mode, x, y, w, h in clears:
        if not mode.isdigit():
            continue
        ink = np.pad(old != int(mode), 1)
        inside = np.zeros(ink.shape, np.uint8)
        inside[y + 1:y + h + 1, x + 1:x + w + 1] = 1
        near = cv2.dilate(inside * ink, FULL).astype(np.uint8)
        if (near.astype(bool) & (inside == 0) & ink & np.pad(old == new, 1)).any():
            out.append((x, y, w, h))
    return out


def strays(old, new, todo):
    """How many pixels changed outside every rect and text box of the image's rows."""
    allowed = np.zeros(old.shape[:2], bool)
    for row in todo:
        soft = 8  # restore_art goes that far past a caption's rect: its halo and the blend
        areas = [(max(x - soft, 0), max(y - soft, 0), w + 2 * soft, h + 2 * soft) if mode.startswith("art") else (x, y, w, h)
                 for mode, x, y, w, h in rects(row)] + ([parse_box(row["box"])[0][:4]] if row["text"] else [])
        for x, y, w, h in areas:
            allowed[y:y + h, x:x + w] = True
    changed = old != new
    return int(((changed.any(-1) if changed.ndim == 3 else changed) & ~allowed).sum())


def glyph_problems(source, new):
    """rectcover for the whole project: glyphs cut by a clear rect (reviewed neighbours: gfx/neighbours.tsv), and pixels
    changed where nothing was declared."""
    seen = {tuple(line.split("\t")[:2]) for line in (GFX / "neighbours.tsv").read_text(encoding="utf-8").splitlines()[1:]}
    out = []
    by_image = {}
    for group in groups():
        for row in rows(group):
            by_image.setdefault(row["image"], []).append(row)
    for image, todo in by_image.items():
        if image not in new:
            continue
        old, now = source.tim(image), tim.Tim(new[image])
        far = strays(old.pixels, now.pixels, todo)
        if far:
            out.append(f"{image}: {far} pixels changed outside its rects and boxes")
        if old.depth in (4, 8):
            for rect in loose_ends(old.pixels, now.pixels, [r for row in todo for r in rects(row)]):
                key = (image, ",".join(map(str, rect)))
                if key not in seen:
                    out.append(f"{image} at {key[1]}: a stroke goes on past the rect; clear all of it, or list the rect "
                               "in gfx/neighbours.tsv once you have seen that it belongs to the art beside it")
    return out


def untouched(old, new, rect, share=.25):
    """The share of the rect's pixels that differ, if it is too small for lettering to have been replaced there."""
    x, y, w, h = rect
    part = (old != new)[y:y + h, x:x + w].any(-1).mean()
    return part if part < share else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groups", nargs="*")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tree", default=str(ROOT / "work" / "disc" / "tree"))
    args = ap.parse_args()
    source, problems = Source(args.tree), []
    new = redrawn(source, args.groups or None, problems)
    if args.check:
        surveyed = survey()
        print(f"{len(surveyed)} images in the survey")
        problems += [f"surveyed, not redrawn: {m}" for m in sorted(surveyed - set(new))]
        problems += [f"redrawn, not surveyed: {m}" for m in sorted(set(new) - surveyed)]
        problems += [f"unchanged: {name}" for name, data in new.items() if data == bytes(source.raw(name))]
        problems += glyph_problems(source, new)
        for image, *rect in places():
            part = untouched(source.tim(image).rgb(), tim.Tim(new.get(image, source.raw(image))).rgb(), rect)
            if part is not None:
                problems.append(f"{image} at {rect}: only {part:.0%} of the pixels changed, the Japanese may still be there")
    else:
        for image, data in new.items():
            pal = source.palette(image)
            old, now = source.tim(image).rgb(pal), tim.Tim(data).rgb(pal)
            out = OUT / f"{image.replace('/', '_')}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(np.concatenate([old, np.full((old.shape[0], 4, 3), 128, np.uint8), now], 1)).save(out)
    print("\n".join(problems + [f"{len(new)} images redrawn, {len(problems)} problems"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
