"""Redraw the game's Japanese graphics text in English: gfx/*.tsv + open-licence fonts -> replaced .TIM files.

    python -X utf8 tools/gfx.py [GROUP ..]        redraw; previews (Japanese | English) in work/gfx/out/GROUP/
    python -X utf8 tools/gfx.py --check           every "todo"/"done" row of docs/re/graphics.md has its images here,
                                                  every text fits its box, no Japanese ink is cut by an erase rect

gfx/<group>.tsv columns:
  image   ARCHIVE/FILE.TIM or ARCHIVE/PACK.PAK/FILE.TIM; empty = the image of the row above
  erase   rects cleared before drawing, `MODE@x,y,w,h`, joined by `;`   (all of an image's rects first, then its texts)
            N        fill with palette index N (4/8bpp)
            #rrggbb  fill with a colour
            kA,B>N   keep palette indices A, B; everything else in the rect becomes N
            xC / yR  repeat column C / row R of the image across the rect
            tX,Y,W,H tile that patch, mirrored, over the rect
            mX,Y     copy the original pixels from X,Y (moves a piece of art)
            fNAME    copy the same rect from another image
            ink      inpaint the dark (or `ink:light`) lettering inside the rect
            art      ending cards: put the artwork under the caption back (gfx/sources.tsv), whole-image rect
  box     x,y,w,h[,l|c|r[,t|m|b]] where the text goes (default c,m)
  style   a key of gfx/styles.json; `name:SIZE` overrides its size
  text    English; `|` breaks a line; empty = only erase
  jp      the Japanese it replaces (for the reader and the reviewer)

Styles: font (path under fonts/), size, axes (variable fonts), mono (1-bit rendering at the pixel grid), fill (palette
index, `#rrggbb`, or [[row, index], ..] by row from the box top), rings (outlines from the letter outwards, 1 px each),
aa (palette index between fill and ring, for smooth edges; not with mono),
glow [colour, radius] (RGB images), lead (line pitch), stagger (px each line steps right), rotate (degrees), narrow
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
    return sorted(p.stem for p in GFX.glob("*.tsv") if p.stem != "sources")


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

    def archive(self, name):
        if name not in self.archives:
            self.archives[name] = extract.members(self.tree / f"{name}.NFP")
        return self.archives[name]

    @functools.lru_cache(None)
    def raw(self, image):
        parts = image.split("/")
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


def text_mask(row, st, size, box):
    """Coverage map of the whole box, or an error string when the text does not fit."""
    x, y, w, h = box[:4]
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
    y0 = {"t": pad, "m": (h - block) // 2, "b": h - pad - block}[va]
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
    if st.get("rotate"):
        m = cv2.getRotationMatrix2D((w / 2, h / 2), st["rotate"], 1)
        out = cv2.warpAffine(out, m, (w, h), flags=cv2.INTER_CUBIC).clip(0, 1)
    return out


def parse_box(text):
    parts = text.split(",")
    return [int(v) for v in parts[:4]] + [(parts[4:] + ["c"])[0] or "c", (parts[5:] + ["m"])[0]]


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
    fill = st["fill"]
    blend(cover * st.get("opacity", 1), fill)
    img[y:y + h, x:x + w] = view.round().clip(0, 255).astype(np.uint8)


def ink_mask(rgb, light=False):
    """Lettering strokes: much darker (or lighter) than their surroundings."""
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    hat = cv2.morphologyEx(grey, cv2.MORPH_TOPHAT if light else cv2.MORPH_BLACKHAT, k)
    return cv2.dilate((hat > 24).astype(np.uint8), FULL, iterations=2)


def caption_mask(rgb):
    """The captions of the ending cards: pure black strokes up to 4 px wide, with their white halo."""
    core = (rgb.max(2) < 24).astype(np.uint8)
    blobs = cv2.dilate(cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), np.ones((5, 5), np.uint8))
    return core & (1 - blobs)


@functools.cache
def art_sources():
    out = {}
    for line in (GFX / "sources.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        image, source, *matrix = line.split("\t")
        out.setdefault(image, []).append((source, np.array([float(v) for v in matrix]).reshape(2, 3)))
    return out


def restore_art(rgb, image, source):
    """Put back the artwork under a caption. Each listed picture is moved into place and fitted to the card's colours in a
    window around every pixel (the cards fade to white and are tinted); where none fits, inpaint."""
    core = caption_mask(rgb)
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


def nearest(palette, colours):
    """Palette index closest to each colour, skipping transparent black."""
    pal = tim.to_rgb(palette).astype(np.int32)
    usable = np.flatnonzero(np.asarray(palette) != 0)
    d = ((colours[:, None].astype(np.int32) - pal[usable][None]) ** 2 * np.array([3, 6, 1])).sum(2)
    return usable[d.argmin(1)]


def erase(state, spec, image, source):
    for part in filter(None, spec.split(";")):
        mode, rect = part.split("@")
        x, y, w, h = (int(v) for v in rect.split(","))
        px = state["px"]
        area = np.s_[y:y + h, x:x + w]
        if re.fullmatch(r"\d+", mode):
            px[area] = int(mode)
        elif mode[0] == "k":
            keep, paper = mode[1:].split(">")
            px[area] = np.where(np.isin(px[area], [int(v) for v in keep.split(",")]), px[area], int(paper))
        elif mode[0] == "x":
            px[area] = px[y:y + h, int(mode[1:])][:, None].copy()
        elif mode[0] == "y":
            px[area] = px[int(mode[1:]), x:x + w][None].copy()
        elif mode[0] == "t" and mode != "text":
            tx, ty, tw, th = (int(v) for v in mode[1:].split(","))
            patch = px[ty:ty + th, tx:tx + tw]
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
        elif mode.startswith("ink"):
            mask = np.zeros(px.shape[:2], np.uint8)
            mask[area] = ink_mask(px[area].copy(), mode.endswith("light"))
            px[:] = cv2.inpaint(px, mask, 3, cv2.INPAINT_TELEA)
        elif mode == "art":
            px[:] = restore_art(px.copy(), image, source)
        else:
            raise ValueError(f"unknown erase mode {mode!r}")


def redraw(image, todo, source, problems):
    """The English .TIM bytes of one image."""
    t = source.tim(image)
    text_styles = [resolve(r["style"]) for r in todo if r["text"]]
    colour = t.depth != 4 and not any(isinstance(s["fill"], int) for s, _ in text_styles)
    state = {"rgb": colour, "px": t.rgb().copy() if colour else t.pixels}
    before = state["px"].copy()
    for row in todo:
        erase(state, row["erase"], image, source)
    for row in todo:
        if not row["text"]:
            continue
        st, size = resolve(row["style"])
        box = parse_box(row["box"])
        cover = text_mask(row, st, size, box)
        if isinstance(cover, str):
            problems.append(f"{row['group']}.tsv:{row['line']} {image}: {cover}")
            continue
        (draw_rgb if colour else draw_indexed)(state["px"], cover, st, box)
    if colour:
        changed = (state["px"] != before).any(-1)
        new = state["px"][changed]
        if t.depth == 16:
            t.pixels[changed] = tim.to_u16(new) | (t.pixels[changed] & 0x8000)
        elif len(new):
            t.pixels[changed] = nearest(t.palettes[0], new)
    return t.to_bytes()


def resolve(name):
    base, _, size = name.partition(":")
    st = styles()[base]
    return st, float(size) if "." in size else int(size or st["size"])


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
            out[image] = redraw(image, todo, source, problems)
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
        if len(cells) < 4 or cells[-1] not in ("todo", "done"):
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


def cut_ink(source):
    """Erase rects whose border runs through lettering: the pixels just outside match ink just inside."""
    out = []
    for group in groups():
        for row in rows(group):
            t = source.tim(row["image"])
            if t.depth != 4:
                continue
            for part in filter(None, row["erase"].split(";")):
                mode, rect = part.split("@")
                if not mode.isdigit():
                    continue
                x, y, w, h = (int(v) for v in rect.split(","))
                p, paper = t.pixels, int(mode)
                pairs = []
                if y:
                    pairs.append((p[y - 1, x:x + w], p[y, x:x + w]))
                if y + h < p.shape[0]:
                    pairs.append((p[y + h, x:x + w], p[y + h - 1, x:x + w]))
                if x:
                    pairs.append((p[y:y + h, x - 1], p[y:y + h, x]))
                if x + w < p.shape[1]:
                    pairs.append((p[y:y + h, x + w], p[y:y + h, x + w - 1]))
                if any(((a != paper) & (b != paper)).any() for a, b in pairs):
                    out.append(f"{group}.tsv:{row['line']} {row['image']}: lettering crosses the edge of {rect}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groups", nargs="*")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tree", default=str(ROOT / "work" / "disc" / "tree"))
    args = ap.parse_args()
    source, problems = Source(args.tree), []
    new = redrawn(source, args.groups or None, problems)
    if args.check:
        missing = sorted(survey() - set(new))
        problems += [f"surveyed, not redrawn: {m}" for m in missing] + cut_ink(source)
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
