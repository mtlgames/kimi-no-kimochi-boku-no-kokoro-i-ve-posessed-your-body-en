"""Walk SCRP modules. All VM addresses (including pointer sites) are CODE-relative."""
import re
import struct
from dataclasses import dataclass

CODE = 22  # SCRP and CODE headers, then three u16s
VOICE = re.compile(rb"@[Vv][^_]_[A-Za-z0-9_]{8}")

OP_SZ = {
    0x11: 4, 0x12: 5, 0x13: 4, 0x14: 0,
    0x20: 2, 0x21: 5, 0x22: 5, 0x28: 1, 0x29: 4, 0x2A: 1,
    0x30: 2, 0x31: 5, 0x32: 2, 0x33: 5, 0x34: 2, 0x35: 5, 0x36: 2, 0x37: 5, 0x38: 2, 0x39: 5,
    0x3A: 1, 0x3B: 1, 0x3C: 1,
    0x40: 2, 0x41: 5, 0x42: 2, 0x43: 5, 0x44: 2, 0x45: 5, 0x46: 1,
    0x50: 2, 0x51: 5, 0x52: 2, 0x53: 5, 0x54: 1,
    0x58: 1, 0x59: 1, 0x5A: 1, 0x5B: 1, 0x5C: 1, 0x5D: 1,
    0x60: 5, 0x61: 1, 0x62: 0, 0x63: 0, 0x64: 0,
    0x70: 3, 0x71: 3, 0x72: 2, 0x73: 2, 0x78: 2, 0x79: 1, 0x80: 4, 0x8F: 0,
}


def u32(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


@dataclass(frozen=True)
class Literal:
    offset: int
    raw: bytes
    pushed: bool  # LEA followed by PUSH, as opposed to a string expression


@dataclass(frozen=True)
class Call:
    pc: int
    function: str
    literals: tuple[Literal, ...]  # since previous syscall, including intervening assignments
    viewer_id: int | None

    def preview(self):
        return b"\n".join(filter(None, (VOICE.sub(b"", item.raw) for item in self.literals)))


def relocations(raw, pos, sites=None):
    end = u32(raw, 4) + 4
    require(raw[end:end+4] == b"TERM" and not any(raw[end+4:]), "bad TERM/pad")
    symbols = {}
    while pos < end:
        tag = raw[pos:pos+4]
        require(tag in (b"NVAR", b"SVAR", b"FUNC"), f"unknown chunk {tag!r}")
        # The loader follows empty names. Only NVAR includes its header in the size.
        limit = pos + u32(raw, pos+4) + (0 if tag == b"NVAR" else 8)
        pos += 8
        while raw[pos]:
            stop = raw.index(0, pos)
            name = raw[pos:stop].decode("ascii")
            pos = stop + 1
            while target := u32(raw, pos):
                if sites is not None:
                    sites.append(pos)
                require(target not in symbols, f"duplicate relocation at {target:#x}")
                symbols[target] = (tag, name)
                pos += 4
            pos += 4
        pos += 1
        require(pos == limit, f"bad {tag!r} size")
    require(pos == end, "bad SCRP size")
    return symbols


def calls(raw):
    """Validate the complete module, then return calls in file order, including dead code."""
    require(raw[:4] == b"SCRP" and raw[8:12] == b"CODE", "bad SCRP/CODE")
    end = 16 + u32(raw, 12)
    code = raw[CODE:end]
    symbols = relocations(raw, end)
    pc = viewer = 0
    starts, targets = set(), set()
    pending, result = [], []
    while pc < len(code) and code[pc]:
        starts.add(pc)
        op = code[pc]
        arg = pc + 1
        if op == 0x10:
            size = struct.unpack_from("<H", code, arg)[0]
            start = arg + 2
            pc = start + size
            require(size and code[pc-1] == 0 and 0 not in code[start:pc-1], f"bad literal at {start:#x}")
            require(code[pc] == 0x22 and u32(code, pc+2) == start, f"bad LEA for {start:#x}")
            pending.append(Literal(start, code[start:pc-1], code[pc+6] == 0x28))
            continue
        if op == 0x15:
            pc = arg + 2 + 8 * code[arg+1]
            targets.update(u32(code, p) for p in range(arg+6, pc, 8))
            continue
        require(op in OP_SZ, f"bad opcode {op:#x} at {pc:#x}")
        if op in (0x11, 0x12, 0x13, 0x60):
            targets.add(u32(code, pc + OP_SZ[op] - 3))
        if op == 0x22:
            require(pending and pending[-1].offset + len(pending[-1].raw) + 1 == pc,
                    f"unexpected LEA at {pc:#x}")
        if op == 0x80:
            tag, fn = symbols.pop(arg)
            require(tag == b"FUNC", f"non-FUNC at {arg:#x}")
            call = Call(pc, fn, tuple(pending), None)
            if fn == "message" and call.preview():
                call = Call(pc, fn, call.literals, viewer)
                viewer += 1
            result.append(call)
            pending.clear()
        elif arg in symbols:
            tag, _ = symbols.pop(arg)
            require((op, tag) in ((0x70, b"NVAR"), (0x71, b"SVAR")), f"bad variable at {arg:#x}")
        pc = arg + OP_SZ[op]

    require(not pending and not symbols, "unconsumed literals or relocations")
    require(targets <= starts, f"targets outside instruction boundaries: {targets - starts}")
    require(0 <= len(code)-pc <= 3 and code[pc-1] == 0x8F and not any(code[pc:]), "bad HALT/pad")
    return result


def rewrite(raw, changes):
    """Replace literals by original file offset and relocate every reference."""
    end = 16 + u32(raw, 12)
    old = raw[CODE:end]
    new = bytearray()
    mapping, refs = {}, []
    pc = 0
    changes = changes.copy()
    while pc < len(old) and old[pc]:
        op = old[pc]
        mapping[pc] = len(new)
        if op == 0x10:
            start = pc + 3
            pc = start + struct.unpack_from("<H", old, pc+1)[0]
            text = changes.pop(CODE + start, old[start:pc-1])
            require(b"\0" not in text, "embedded NUL")
            mapping[start] = len(new) + 3
            new.extend(struct.pack("<BH", op, len(text)+1) + text + b"\0")
            continue
        if op == 0x15:
            size = 3 + 8 * old[pc+2]
            refs.extend(range(len(new)+7, len(new)+size, 8))
        else:
            size = 1 + OP_SZ[op]
            if op in (0x11, 0x12, 0x13, 0x22, 0x60):
                refs.append(len(new) + size - 4)
            if op in (0x70, 0x71, 0x80):
                mapping[pc+1] = len(new) + 1
        new.extend(old[pc:pc+size])
        pc += size
    require(not changes, f"unused replacements {list(changes)}")
    for site in refs:
        struct.pack_into("<I", new, site, mapping[u32(new, site)])
    new += bytes((-len(new)) % 4)
    sites = []
    relocations(raw, end, sites)
    tail = bytearray(raw[end:u32(raw, 4)+8])
    for site in sites:
        struct.pack_into("<I", tail, site-end, mapping[u32(raw, site)])
    result = bytearray(raw[:CODE]) + new + tail
    struct.pack_into("<I", result, 4, len(result)-8)
    struct.pack_into("<I", result, 12, len(new)+6)
    calls(result)
    return bytes(result)
