"""Which script rows can follow which, read from the bytecode, so the story export can label alternatives.

labels(source, rows) -> {row id: [note lines to print above it]}. A row that simply follows the one above it gets no note.
Pictures whose lettering we redrew are listed where they appear, with their English, so they are read with the branches.
"""
import functools
import re
from collections import defaultdict
from pathlib import Path

import extract
import scenes
import spc

ROOT = Path(__file__).resolve().parents[1]
SCR = ROOT / "work" / "disc" / "tree" / "SCR.NFP"
SHOWN = 6  # list this many predecessors by name
FACTS = 4  # a path remembers this many flag tests; the paired tests stand close together


@functools.cache
def scripts():
    return extract.members(SCR)


@functools.cache
def pictures():
    """{EF036: its English} for the redrawn story pictures (gfx/*.tsv); scenery signs are not story text."""
    import gfx
    out = defaultdict(list)
    for group in ("papers", "screens"):
        for row in gfx.rows(group):
            if row["image"].startswith("BGT/") and row["text"]:
                out[row["image"][4:-4].upper()].append(row["text"].replace("|", " "))
    return {name: " / ".join(text) for name, text in out.items()}


def first_offset(row):
    return int(re.split(r"[,;:+-]", row["offsets"])[0], 16)


def following(nxt, start, stops):
    """The text rows reached from `start` before any other text row."""
    found, seen, work = set(), set(), [start]
    while work:
        pc = work.pop()
        if pc in seen or pc not in nxt:
            continue
        seen.add(pc)
        if pc in stops:
            found.add(stops[pc])
        else:
            work += nxt[pc]
    return found


def labels(source, rows):
    """rows: the script's TSV rows ({id, offsets}) in file order."""
    if source not in scripts():
        return {}
    raw = bytes(scripts()[source])
    nxt = scenes.flow(raw)
    at = {}
    for row in rows:
        pc = first_offset(row) - spc.CODE - 3
        spc.require(pc in nxt, f"{row['id']}: no instruction at {pc:#x}")
        at[pc] = row["id"]
    before = defaultdict(set)
    for name in following(nxt, 0, at):
        before[name].add("the start")
    for pc, name in at.items():
        for later in following({**nxt, -1: nxt[pc]}, -1, at):
            before[later].add(name)
    after = defaultdict(set)
    for name, came in before.items():
        for earlier in came - {name}:
            after[earlier].add(name)
    order = {row["id"]: n for n, row in enumerate(rows)}
    notes, above = defaultdict(list), None
    for row in rows:
        name = row["id"]
        came = sorted(before[name] - {name}, key=lambda n: order.get(n, -1))
        if above is None:
            expected = ["the start"]
        else:
            expected = [above]
        if came != expected:
            short = [n.removeprefix(source[:-4]) for n in came]
            text = ", ".join(short[:SHOWN]) + (f" and {len(short) - SHOWN} more" if len(short) > SHOWN else "")
            if not came:
                notes[name].append("~~ BRANCH: no way in from the start of the script (cut or debug text)")
            elif above in came:
                notes[name].append(f"~~ JOIN: also reached from {text}")
            else:
                notes[name].append(f"~~ BRANCH: an alternative, not after the row above; follows {text}")
        ways = sorted(after[above or "the start"], key=order.get)
        if name in ways and len(ways) > 1:
            notes[name].append("~~ FORK: the player sees only one of these next: "
                               + ", ".join(n.removeprefix(source[:-4]) for n in ways))
        above = name
    for pc, load in shown(raw, nxt):
        if load in pictures():
            for name in sorted(following(nxt, pc, at), key=order.get):
                note = (f"~~ PICTURE {load} comes up here, behind every row until the scene changes. It reads: "
                        f"{pictures()[load]}")
                if note not in notes[name]:
                    notes[name].append(note)
    return notes


def shown(raw, nxt):
    """[(pc of a bgput, picture it shows)]: the last bgload on each path to it, not the last one in the file.

    Scripts load the picture and choose the scene in two separate tests of one flag, so a path carries the latest tests'
    outcomes along (`known`) until a setvar."""
    calls, tests = {c.pc: c for c in spc.calls(raw)}, flag_tests(raw, nxt)
    seen, work, puts = set(), [(0, None, ())], set()
    while work:
        state = pc, load, known = work.pop()
        if pc not in nxt or state in seen:
            continue
        seen.add(state)
        call = calls.get(pc)
        if call and call.function == "bgload":
            load = next((lit.raw.decode("cp932", "replace").upper() for lit in call.literals), None)
        elif call and call.function == "bgput":
            if load:
                puts.add((pc, load))
            load = None
        elif call and call.function == "setvar":
            known = ()
        if pc not in tests:
            work += [(p, load, known) for p in nxt[pc]]
            continue
        var, value, equal_first = tests[pc]
        for p, equal in zip(nxt[pc], (equal_first, not equal_first), strict=True):
            clash = any(v == var and (e != equal if k == value else e and equal) for v, k, e in known)
            if not clash:
                fact = (var, value, equal)
                work.append((p, load, known if fact in known else (*known, fact)[-FACTS:]))
    return sorted(puts)


def flag_tests(raw, nxt):
    """{pc of a JZ: (variable, value, whether its first way out means equal)} for `if (getvar(v) == k)` and `!=`."""
    code, gets, out = raw[spc.CODE:], {c.pc for c in spc.calls(raw) if c.function == "getvar"}, {}
    for pc in nxt:
        if code[pc] == 0x12 and pc - 21 in gets and code[pc-31] == 0x29 and code[pc-8] == 0x33 and code[pc-2] in (0x5C, 0x5D):
            out[pc] = (int.from_bytes(code[pc-30:pc-26], "little"), int.from_bytes(code[pc-6:pc-2], "little"),
                       code[pc-2] == 0x5D)
    return out
