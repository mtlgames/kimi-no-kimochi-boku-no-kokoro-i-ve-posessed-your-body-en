"""Walk an original SCRP module beside its rebuilt copy and accept only the planned differences.

Planned: the text of translated literals, and one translated `message` call turning into an optional `messclr` plus one
or more `message` calls with a `messclr` between them. Everything else (opcodes, operands, jump and switch targets,
string addresses, syscall and variable relocations, headers) must be the original's, moved."""
import re
import struct
import unicodedata

import latin
import scenes
import spc
import textform
from spc import CODE, OP_SZ, require, u32

WAITS = {b"\x81\x9c": "{wait}", b"\x81\xa5": "{page}"}
TARGETS = (0x11, 0x12, 0x13, 0x22, 0x60)  # opcodes whose last four bytes are a code address


def decode(raw, pairs):
    """(text as drawn, control codes, [(text before the pause, pause)]).
    `pairs`: {two-byte code: two letters} read from the built font."""
    text, codes, pauses, i = [], [], [], 0
    while i < len(raw):
        m = textform.RAW.match(raw[i:i + 13].decode("latin-1")) if raw[i:i + 1] == b"@" else None
        if m:
            codes.append(m[0])
            i += len(m[0])
            continue
        if raw[i] >= 0x80:
            two = bytes(raw[i:i + 2])
            if two in WAITS:
                codes.append(WAITS[two])
                pauses.append(("".join(text), WAITS[two]))
            else:
                text.append(pairs.get(two) or two.decode("cp932", "replace"))
            i += 2
        else:
            text.append(chr(raw[i]))
            i += 1
    return "".join(text), codes, pauses


def norm(text):
    """What two spellings of a string must share: the letters, whatever the wrapping and padding."""
    return "".join(unicodedata.normalize("NFKC", textform.TOKEN.sub("", text)).split())


def dedupe(items):
    return [x for n, x in enumerate(items) if not n or x != items[n - 1]]


class Module:
    def __init__(self, raw):
        self.raw = raw
        self.calls = {c.pc: c for c in spc.calls(raw)}  # validates magic, literals, targets and relocations
        self.end = 16 + u32(raw, 12)
        self.code = raw[CODE:self.end]
        self.symbols = spc.relocations(raw, self.end)

    def size(self, pc):
        op = self.code[pc]
        if op == 0x10:
            return 3 + struct.unpack_from("<H", self.code, pc + 1)[0]
        return 3 + 8 * self.code[pc + 2] if op == 0x15 else 1 + OP_SZ[op]

    # The two matchers below cover instructions that walk() does not compare one by one, so every byte of them,
    # operands included, has to be the one expected.

    def syscall(self, pc, name, argc):
        """The syscall of `name` with `argc` arguments at pc (12 bytes), or None."""
        call = self.calls.get(pc + 5)
        want = b"\x29" + struct.pack("<I", argc) + b"\x80\0\0\0\0\x2a\0"
        return call if call and call.function == name and self.code[pc:pc + 12] == want else None

    def clear(self, pc):
        """End of a `messclr` call at pc, or None."""
        return pc + 12 if self.syscall(pc, "messclr", 0) else None

    def message(self, pc):
        """(end, [literal bytes], syscall pc) of a `message` call made of pushed literals at pc, or None."""
        c, args = self.code, []
        while pc < len(c) and c[pc] == 0x10:
            lea = pc + self.size(pc)
            if c[lea:lea + 8] != b"\x22\0" + struct.pack("<I", pc + 3) + b"\x28\0":  # LEA, PUSH
                return None
            args.append(c[pc + 3:lea - 1])
            pc = lea + 8
        call = self.syscall(pc, "message", len(args))
        if not call or c[pc + 12:pc + 18] != b"\x31\x0f" + struct.pack("<I", 4 * len(args)):
            return None
        return pc + 18, args, call.pc


def font_pairs(data):
    """{code: two letters} of the glyph slots the build redrew, read from the bitmaps of FNT15X15.DAT."""
    shapes = {}
    for a in latin.GLYPHS:
        for b in latin.GLYPHS:
            shapes.setdefault(latin.bitmap(a + b), a + b)
    pairs = {code: shapes[bytes(data[at:at + 30])] for code, at in latin.slots() if bytes(data[at:at + 30]) in shapes}
    pairs[latin.SPACE] = "  "
    return pairs


def plan(name, entries, en, secrets):
    """What the build changes in one module: ({message pc: (jp, en, portrait)}, {literal file offset: English},
    {key: entry}, {offsets of protected literals}). `entries`: the module's rows of tools/extract.py; `secrets`:
    iterator over the new name keys."""
    messages, literals, keys, protected = {}, {}, {}, set()
    for e in entries:
        offset = e.parts[0][0]
        if e.data:
            if e.box == "strcmp" and name == "S_000003.SPC" and (secret := next(secrets, None)) is not None:
                literals[offset] = secret
            else:
                protected.update(off for off, _ in e.parts)  # listed in script/data.tsv: stays as it is
        elif e.key not in en:
            continue
        elif e.box == "message":
            first = offset - CODE - 3
            messages[first] = (e.fields()[3], en[e.key], bool(e.speaker))
            keys[first] = e
        else:
            literals[offset] = en[e.key]
            keys[offset] = e
    return messages, literals, keys, protected


def walk(old, new, messages, literals, pairs):
    """Compare one module. Returns ([(original pc of a message, [rows of each rebuilt call], [its syscall pc])],
    {original pc: rebuilt pc}) and raises on any difference the build does not plan.

    `messages`: {original pc of a translated message: (jp, en, portrait)}
    `literals`: {file offset of a translated literal: English}"""
    a, b = Module(old), Module(new)
    for lo, hi, what in ((0, 4, "magic"), (8, 12, "CODE magic"), (16, CODE, "code header")):
        require(old[lo:hi] == new[lo:hi], f"{what} changed")
    require(not any(new[u32(new, 4) + 8:]), "data after the module")
    spans = scenes.message_spans(old)  # the message calls of the original
    moved, sites, added, targets, found = {}, {}, {}, [], []
    p = q = 0
    while p < len(a.code) and a.code[p]:
        require(q < len(b.code), "code ends early")
        moved[p] = q
        if p in spans:
            require(got := a.message(p), f"{p:#x}: the original message call has an unknown shape")
            end, args, site = got
            sites[site + 1] = None
            want = messages.get(p)
            if want:
                jp, en, portrait = want
                if (after := b.clear(q)) is not None:
                    added[q + 6] = (b"FUNC", "messclr")
                    q = after
            calls, at_new = [], []
            while True:
                got = b.message(q)
                require(got, f"{p:#x}: no message call where one is expected")
                q, rows, new_site = got
                at_new.append(new_site)
                if calls:
                    added[new_site + 1] = (b"FUNC", "message")
                else:
                    sites[site + 1] = new_site + 1
                calls.append(rows)
                if not want:
                    require(rows == args, f"{p:#x}: untranslated message changed")
                    break
                drawn = norm("".join(decode(r, pairs)[0] for c in calls for r in c))
                require(norm(en).startswith(drawn), f"{p:#x}: message text is not the script's")
                after = b.clear(q)
                more = after is not None and b.message(after)
                if drawn == norm(en) and not (more and more[1] and not any(decode(r, pairs)[0].strip() for r in more[1])):
                    break
                require(more, f"{p:#x}: message text ends early")
                added[q + 6] = (b"FUNC", "messclr")
                q = after
            if want:
                check_codes(p, jp, en, calls, pairs)
            found.append((p, calls, at_new))
            p = end
            continue
        size, op = a.size(p), a.code[p]
        require(b.code[q] == op, f"{p:#x}: opcode {op:#x} became {b.code[q]:#x}")
        was, now = a.code[p:p + size], b.code[q:q + b.size(q)]
        if op == 0x10:
            english = literals.get(CODE + p + 3)
            if english is None:
                require(was == now, f"{p:#x}: literal changed, and nothing translates it")
            else:
                text, codes, _ = decode(now[3:-1], pairs)
                require(norm(text) == norm(english), f"{p:#x}: literal is not the script's")
                require(codes == decode(was[3:-1], pairs)[1], f"{p:#x}: literal's control codes changed")
            moved[p + 3] = q + 3
        else:
            require(len(was) == len(now), f"{p:#x}: instruction size changed")
            fields = range(7, size, 8) if op == 0x15 else [size - 4] if op in TARGETS else []
            plain, other = bytearray(was), bytearray(now)
            for at in fields:
                targets.append((p, u32(was, at), u32(now, at)))
                plain[at:at + 4] = other[at:at + 4] = bytes(4)
            require(plain == other, f"{p:#x}: operands changed")
            moved[p + 1] = q + 1
        p += size
        q += len(now)
    require(not any(a.code[p:]) and not any(b.code[q:]), "code after the end")
    for at, was, now in targets:
        require(moved.get(was) == now, f"{at:#x}: target {was:#x} points to {now:#x}, not to its moved place")

    want = dict(added)
    for site, symbol in a.symbols.items():
        place = sites[site] if site in sites else moved.get(site)
        require(place is not None, f"relocation at {site:#x} has no place")
        want[place] = symbol
    require(want == b.symbols, "relocation table is not the original's, moved")
    chunks = [scenes.tables(x.raw, x.end) for x in (a, b)]
    names = [[(tag, [n for n, _ in entries]) for tag, entries in c] for c in chunks]
    for tag, entries in names[1]:
        if tag == b"FUNC":
            was = next(e for t, e in names[0] if t == tag)
            entries[:] = [n for n in entries if n in was or n not in (b"message", b"messclr")]
    require(names[0] == names[1], "relocation chunk names changed")
    return found, moved


def check_codes(pc, jp, en, calls, pairs):
    """Voices, faces, highlights and pauses survive; every box that is left behind waits for the button."""
    original = textform.RAW.findall(jp.replace("[86][A1]", ""))
    got = [c for call in calls for r in call for c in decode(r, pairs)[1]]

    def kind(codes, letter):
        return [c for c in codes if c[:2].upper() == "@" + letter]

    require(kind(got, "V") == kind(original, "V"), f"{pc:#x}: voice codes changed")
    require(dedupe(kind(got, "F")) == dedupe(kind(original, "F")), f"{pc:#x}: face codes changed")
    links = [f"@D_{int(n):04d}" if n else "@D_FFFF" for n in
             (m[0][2:-1] if m[0] != "</d>" else "" for m in textform.TOKEN.finditer(en)
              if m[0].startswith("<d") or m[0] == "</d>")]
    require(kind(got, "D") == links, f"{pc:#x}: dictionary links changed")
    require(kind(got, "P") == [f"@P_{c[2:-1]}" for c in textform.TOKEN.findall(en) if c.startswith("{p")
                                and c != "{page}"], f"{pc:#x}: @P codes changed")
    check_pauses(pc, jp, en, calls, pairs)


def check_pauses(pc, jp, en, calls, pairs):
    """The pauses are the source's, closing one included, each after the same text. The one change allowed: a box
    that is cleared for the next one ends in {wait}, added there or in place of a {page}."""
    source = en + textform.split_message(jp.replace("[86][A1]", ""))[3]
    want = [(len(norm(source[:m.start()])), m[0]) for m in re.finditer(r"\{(?:wait|page)\}", source)]
    require([w for _, w in want] == [c for c in textform.RAW.findall(jp) if c in ("{wait}", "{page}")],
            f"{pc:#x}: the script's pauses are not the original's")
    got, drawn = [], ""
    for n, call in enumerate(calls):
        for row in call:
            text, _, pauses = decode(row, pairs)
            got += [(len(norm(drawn + before)), pause) for before, pause in pauses]
            drawn += text
        if n + 1 < len(calls):
            require(call and call[-1].endswith(b"\x81\x9c"), f"{pc:#x}: a box is cleared without a wait")
            at = len(norm(drawn))
            here = [i for i, (where, _) in enumerate(want) if where == at]
            if here:
                want[here[-1]] = (at, "{wait}")
            else:
                want.insert(sum(where < at for where, _ in want), (at, "{wait}"))
    require(got == want, f"{pc:#x}: pauses changed: {got} for {want}")
