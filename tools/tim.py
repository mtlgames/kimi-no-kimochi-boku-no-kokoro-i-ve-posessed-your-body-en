"""PS1 .TIM images and the game's .PAK archives (docs/re/disc.md), to numpy arrays and back.

A 4/8bpp image is an array of palette indices, a 16bpp one an array of raw u16 colours (bit 15 = STP)."""
import struct

import numpy as np

DEPTH = {0: 4, 1: 8, 2: 16}


class Tim:
    def __init__(self, raw):
        magic, flags = struct.unpack_from("<2I", raw, 0)
        if magic != 0x10 or flags & 7 not in DEPTH:
            raise ValueError("not a 4/8/16bpp TIM")
        self.depth = DEPTH[flags & 7]
        pos, self.palettes = 8, None
        if flags & 8:
            size, _x, _y, w, h = struct.unpack_from("<I4H", raw, pos)
            self.palettes = np.frombuffer(raw, "<u2", w * h, pos + 12).reshape(h, w)
            pos += size
        size, self.x, self.y, w, h = struct.unpack_from("<I4H", raw, pos)
        self.start = pos + 12
        data = np.frombuffer(raw, np.uint8, w * h * 2, self.start)
        if self.depth == 16:
            self.pixels = data.view("<u2").reshape(h, w).copy()
        elif self.depth == 8:
            self.pixels = data.reshape(h, w * 2).copy()
        else:
            self.pixels = np.stack([data & 15, data >> 4], 1).reshape(h, w * 4).copy()
        self.raw = raw

    def to_bytes(self):
        """The file with its pixels replaced; everything else, padding included, stays."""
        p = self.pixels
        if self.depth == 16:
            data = p.astype("<u2").tobytes()
        elif self.depth == 8:
            data = p.astype(np.uint8).tobytes()
        else:
            p = p.reshape(-1, 2).astype(np.uint8)
            data = (p[:, 0] | p[:, 1] << 4).tobytes()
        return self.raw[:self.start] + data + self.raw[self.start + len(data):]

    def rgb(self, palette=None):
        """h x w x 3 uint8, through `palette` (16 or 256 u16 colours; the file's own by default)."""
        if self.depth == 16:
            return to_rgb(self.pixels)
        if palette is None:
            palette = self.palettes[0]
        return to_rgb(np.asarray(palette))[self.pixels]


def to_rgb(colours):
    c = np.asarray(colours).astype(np.uint32)
    return np.stack([((c >> s & 31) * 255 // 31).astype(np.uint8) for s in (0, 5, 10)], -1)


def to_u16(rgb):
    v = (np.asarray(rgb).astype(np.uint32) * 31 + 127) // 255
    return (v[..., 0] | v[..., 1] << 5 | v[..., 2] << 10).astype(np.uint16)


def unpack(src, size):
    """PackBits as 0x80043ddc reads it: negative = that many literals, positive = a run."""
    out, i = bytearray(), 0
    while len(out) < size:
        n = src[i]
        if n > 127:
            out += src[i + 1:i + 257 - n]
            i += 257 - n
        else:
            out += src[i + 1:i + 2] * n
            i += 2
    return bytes(out)


def pack(data):
    out, i, literal = bytearray(), 0, bytearray()

    def flush():
        for k in range(0, len(literal), 126):
            part = literal[k:k + 126]
            out.append(256 - len(part))
            out.extend(part)
        literal.clear()

    while i < len(data):
        n = 1
        while n < 126 and i + n < len(data) and data[i + n] == data[i]:
            n += 1
        if n > 2:
            flush()
            out += bytes((n, data[i]))
        else:
            literal.extend(data[i:i + n])
        i += n
    flush()
    return bytes(out)


def pak_entries(raw):
    """{name: decompressed file} of a .PAK, in directory order."""
    count, base = struct.unpack_from("<2I", raw, 0)
    out = {}
    for i in range(count):
        name, rel = struct.unpack_from("<12sI", raw, 16 + 16 * i)
        size, _packed, kind, _ = struct.unpack_from("<4I", raw, base + rel)
        body = raw[base + rel + 16:]
        out[name.rstrip(b"\0").decode("ascii")] = unpack(body, size) if kind else bytes(body[:size])
    return out


def pak_replace(raw, new):
    """The .PAK with the files of `new` ({name: bytes}) swapped in; the others keep their bytes."""
    count, base = struct.unpack_from("<2I", raw, 0)
    head, body, names = bytearray(raw[:base]), bytearray(), set()
    spans = [struct.unpack_from("<12sI", raw, 16 + 16 * i) for i in range(count)]
    for i, (name, rel) in enumerate(spans):
        name = name.rstrip(b"\0").decode("ascii")
        size, packed, kind, zero = struct.unpack_from("<4I", raw, base + rel)
        old = raw[base + rel:base + rel + 16 + (packed or size)]
        if name in new:
            names.add(name)
            data = new[name]
            if len(data) != size:
                raise ValueError(f"{name}: {len(data)} bytes, was {size}")
            comp = pack(data) if kind else data
            old = struct.pack("<4I", size, len(comp) if kind else packed, kind, zero) + comp
        struct.pack_into("<I", head, 16 + 16 * i + 12, len(body))
        body += old + bytes(-len(old) % 4)
    if set(new) - names:
        raise KeyError(f"not in this PAK: {sorted(set(new) - names)}")
    return bytes(head + body)
