"""Re-emit SCRP modules with English dialogue: any number of rows per message, extra boxes where a block outgrows 7.

The original keeps one VM argument per row and clears the box itself (message .. messclr). English needs more rows, so
each message call is rebuilt: literals for its rows, and where the box is full a wait mark, a messclr and a new message.
Every code offset and the FUNC relocation table are regenerated. Without edits the output is byte-identical.
"""
import re
import struct
from collections import defaultdict

import spc
import textform
from latin import SPACE
from spc import CODE, OP_SZ, require, u32

BOX_ROWS = 7
WAIT, PAGE = b"\x81\x9c", b"\x81\xa5"
MARK = {"{wait}": WAIT, "{page}": PAGE}


# ---- English rows to message arguments ----

def encode_row(text, font, lead=b""):
    """One row as cells. Pairs run on across highlights: a link's colour starts and ends on the pair holding its edge."""
    codes, plain = [], ""
    pos = 0
    for m in textform.TOKEN.finditer(text):
        plain += text[pos:m.start()]
        codes.append((len(plain), m[0]))
        pos = m.end()
    plain += text[pos:]
    cells, at = [], []  # encoded cells and the character each starts at
    i = 0
    while i < len(plain):
        pair = plain[i:i+2]
        if ord(pair[0]) > 126 or len(pair) > 1 and ord(pair[1]) > 126:
            wide = ord(pair[0]) > 126
            cells.append(pair[0].encode("cp932") if wide else font.encode(pair[0]))
            at.append(i)
            i += 1
        else:
            cells.append(font.encode(pair))
            at.append(i)
            i += 2
    out = bytearray(lead)
    pending = list(codes)
    for n, cell in enumerate(cells):
        end = at[n+1] if n+1 < len(at) else len(plain)
        while pending and pending[0][1] != "</d>" and pending[0][0] < end:
            out += raw_code(pending.pop(0)[1])
        out += cell
        while pending and pending[0][1] == "</d>" and pending[0][0] <= end:
            out += raw_code(pending.pop(0)[1])
    for _, code in pending:
        out += raw_code(code)
    return bytes(out)


def raw_code(token):
    if token in MARK:
        return MARK[token]
    if token == "</d>":
        return b"@D_FFFF"
    if token.startswith("<d"):
        return b"@D_%04d" % int(token[2:-1])
    if token.startswith("{p"):
        return b"@P_" + token[2:-1].encode("ascii")
    raise ValueError(f"no code for {token}")


def segments(jp, en, portrait):
    """[(codes before the text, [row texts], wait token)]: the message cut at every wait, voice and face change."""
    lead, blank, args, close = textform.split_message(jp.replace("[86][A1]", ""))
    middle = textform.centred(args)
    raw = [m[0] for a in args for m in textform.RAW.finditer(a)]
    voices = [t for t in raw if t[:2].upper() == "@V"]
    faces = [t for t in raw if t[:2].upper() == "@F"]
    width = textform.BOXES["portrait" if portrait else "message"][0]
    out, codes = [], list(lead)
    for piece in re.split(r"(\{(?:page|wait|voice|face:\w+)\})", en + close):
        if piece == "{voice}":
            codes.append(voices.pop(0))
        elif piece.startswith("{face:"):
            codes.append(faces.pop(0))
        elif piece in MARK:
            if out and not out[-1][2]:
                out[-1][2] = piece
            else:
                out.append([codes, [""], piece])
                codes = []
        elif piece.strip():
            got = [r for para in piece.strip().split("{line}") for r in textform.wrap(para.strip(), width)]
            if middle:
                got = [centre(r, width) for r in got]
            out.append([codes, got, ""])
            codes = []
    require(not voices and not faces, "voice or face code lost")
    if codes:
        out.append([codes, [], ""])
    return out, blank


def centre(row, width):
    """The row behind leading blanks. They shift the letter pairs, so the padded row is measured again."""
    pad = max(0, width - textform.cells(row)) // 2
    while pad and textform.cells(" " * pad + row) > width:
        pad -= 1
    return " " * pad + row


def pages(jp, en, portrait, used, font):
    """(calls, rows in the last box, clear the box first?). A call is a list of argument byte strings."""
    parts, blank = segments(jp, en, portrait)
    clear = False
    first = len(parts[0][1]) if parts else 0
    if used and used + min(first, BOX_ROWS) > BOX_ROWS:
        clear, used = True, 0
    total = sum(len(p[1]) for p in parts)
    blank = max(0, min(blank, BOX_ROWS - used - total)) if not used else 0
    calls, call, face = [], [SPACE] * blank, None
    used += blank
    lead = SPACE if portrait else b""
    for codes, texts, wait in parts:
        for code in codes:
            if code[:2].upper() == "@F":
                face = code.encode("ascii")
        need = len(texts)
        if used + need > BOX_ROWS and used and (need <= BOX_ROWS) and calls + [call] != [[]]:
            close(calls, call)
            call, used = [face] if face and portrait else [], 0
            codes = [c for c in codes if c[:2].upper() != "@F"]
        call += [c.encode("ascii") for c in codes]
        for n, text in enumerate(texts):
            if used == BOX_ROWS:
                close(calls, call)
                call, used = [face] if face and portrait else [], 0
            call.append(encode_row(text, font, lead) or SPACE)
            used += 1
        if wait:
            call[-1] += MARK[wait]
    calls.append(call)
    for c in calls:
        require(all(0 < len(a) < 256 for a in c) and sum(len(a) + 1 for a in c) <= 640, f"message too long: {en}")
    return calls, used, clear


def close(calls, call):
    """End a full box: its last row waits for the button and the box is cleared."""
    if call[-1].endswith(PAGE):
        call[-1] = call[-1][:-2]
    if not call[-1].endswith(WAIT):
        call[-1] += WAIT
    calls.append(call)


# ---- bytecode ----

def tables(raw, pos):
    """[[tag, [[name, [targets]]]]] of the relocation chunks."""
    end = u32(raw, 4) + 4
    out = []
    while pos < end:
        tag, names = raw[pos:pos+4], []
        pos += 8
        while raw[pos]:
            stop = raw.index(0, pos)
            name, pos, targets = raw[pos:stop], stop + 1, []
            while u32(raw, pos):
                targets.append(u32(raw, pos))
                pos += 4
            pos += 4
            names.append([name, targets])
        pos += 1
        out.append([tag, names])
    return out


def pack_tables(chunks):
    out = b""
    for tag, names in chunks:
        body = b"".join(n + b"\0" + b"".join(struct.pack("<I", t) for t in ts) + bytes(4) for n, ts in names) + b"\0"
        out += tag + struct.pack("<I", len(body) + (8 if tag == b"NVAR" else 0)) + body
    return out + b"TERM"


def message_spans(raw):
    """{pc of the first literal: (pc of the syscall, call)} for message calls made only of pushed literals."""
    code, out = raw[CODE:16 + u32(raw, 12)], {}
    for call in spc.calls(raw):
        args = [lit for lit in call.literals if lit.pushed]  # the others are assigned to variables before the call
        if call.function != "message" or not args:
            continue
        pc = args[0].offset - 3
        ok = True
        for lit in args:
            ok = ok and lit.offset - 3 == pc
            pc = lit.offset + len(lit.raw) + 1 + 6 + 2  # LEA, PUSH
        n = len(args)
        ok = ok and code[pc] == 0x29 and u32(code, pc+1) == n and pc + 5 == call.pc
        tail = call.pc + 5
        ok = ok and code[tail] == 0x2A and code[tail+2:tail+4] == b"\x31\x0f" and u32(code, tail+4) == 4 * n
        if ok:  # else its arguments are computed (debug digits): rewrite() swaps those literals in place
            out[args[0].offset - 3] = call
    return out


def flow(raw):
    """{pc: [next pcs]} for every instruction; a CALL goes to its target and to the next instruction."""
    code, pc, nxt = raw[CODE:16 + u32(raw, 12)], 0, {}
    while pc < len(code) and code[pc]:
        op = code[pc]
        if op == 0x10:
            end = pc + 3 + struct.unpack_from("<H", code, pc+1)[0]
            nxt[pc] = [end]
        elif op == 0x15:
            end = pc + 3 + 8 * code[pc+2]
            nxt[pc] = [end] + [u32(code, p) for p in range(pc+7, end, 8)]
        else:
            end = pc + 1 + OP_SZ[op]
            jump = [u32(code, end-4)] if op in (0x11, 0x12, 0x13, 0x60) else []
            nxt[pc] = jump + ([] if op in (0x11, 0x14, 0x8F) else [end])
        pc = end
    return nxt


def paginate(raw, english, font):
    """{first literal pc: (calls, clear first)}. `english` maps the same pc to (jp, en, portrait) or is missing."""
    spans, clears = message_spans(raw), {c.pc for c in spc.calls(raw) if c.function == "messclr"}
    nxt = flow(raw)
    state, done, work = {0: 0}, {}, [0]
    rounds = defaultdict(int)
    while work:
        pc = work.pop()
        used = state[pc]
        if pc in spans:
            call = spans[pc]
            if pc in english:
                calls, used, clear = pages(*english[pc], used, font)
                done[pc] = (calls, clear)
            else:
                used = min(BOX_ROWS, used + sum(a.pushed and not a.raw.startswith(b"@") for a in call.literals))
            after = [call.pc + 5]
        else:
            if pc in clears:
                used = 0
            after = nxt[pc]
        for p in after:
            if p in nxt and used > state.get(p, -1) and rounds[p] < 40:
                state[p] = used
                rounds[p] += 1
                work.append(p)
    for pc in english:  # after a HALT: no way in, so it starts an empty box
        if pc not in done:
            calls, _, clear = pages(*english[pc], 0, font)
            done[pc] = (calls, clear)
    return done


def rewrite(raw, changes, blocks):
    """spc.rewrite plus rebuilt message calls. `changes`: literals by file offset; `blocks`: paginate()'s result."""
    end = 16 + u32(raw, 12)
    old = raw[CODE:end]
    chunks = tables(raw, end)
    spans = message_spans(raw) if blocks else {}
    new, mapping, refs, added = bytearray(), {}, [], []
    pc, changes = 0, dict(changes)

    def syscall(name, argc):
        new.extend(b"\x29" + struct.pack("<I", argc))
        added.append((name, len(new) + 1))
        new.extend(b"\x80\0\0\0\0\x2a\0")

    while pc < len(old) and old[pc]:
        op = old[pc]
        mapping[pc] = len(new)
        if pc in blocks:
            call = spans[pc]
            calls, clear = blocks[pc]
            if clear:
                syscall(b"messclr", 0)
            for n, args in enumerate(calls):
                if n:
                    syscall(b"messclr", 0)
                for text in args:
                    new.extend(struct.pack("<BH", 0x10, len(text)+1) + text + b"\0")
                    new.extend(b"\x22\0" + struct.pack("<I", len(new) - len(text) - 1) + b"\x28\0")
                syscall(b"message", len(args))
                new.extend(b"\x31\x0f" + struct.pack("<I", 4 * len(args)))
            pc = call.pc + 13
            mapping[call.pc + 1] = None
            continue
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
    funcs = next(names for tag, names in chunks if tag == b"FUNC")
    for _, names in chunks:
        for entry in names:
            entry[1] = [mapping[t] for t in entry[1] if mapping[t] is not None]
    for name, site in added:
        entry = next((e for e in funcs if e[0] == name), None)
        if entry is None:
            entry = [name, []]
            funcs.append(entry)
        entry[1].append(site)
    result = bytearray(raw[:CODE]) + new + pack_tables(chunks)
    struct.pack_into("<I", result, 4, len(result)-8)
    struct.pack_into("<I", result, 12, len(new)+6)
    spc.calls(result)
    return bytes(result)
