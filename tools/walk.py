"""Play every line of the script modules on the built disc and shoot every text box and choice.

    python -X utf8 tools/walk.py [NAME ...] [--jobs 8] [--force]      default: all modules of SCR.NFP

One cold boot per module (tools/debug/walk.lua: no jump is taken, so every branch runs), into work/qa/walk/<NAME>/.
A module whose built bytes, engine files and walker are unchanged is skipped. Writes build/strings.tsv first and fails
when a module stops early or a text call of the module never ran."""
import argparse
import hashlib
import re
import sys
from pathlib import Path

from skill import SCRIPTS, SKILL

sys.path.append(SCRIPTS)
import align  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import pool  # noqa: E402
import spc  # noqa: E402
import unpack  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "build/kimi_en.cue"
OUT = ROOT / "work/qa/walk"
FRAMES = 200000  # walk.lua stops at the end of the module
TEXT = ("message", "messselect", "messselect2", "fukidashi")  # a hang in one of these is a finding, never left out


def numbers():
    """{row id: its number}, and build/strings.tsv for textcover.py (the number stands in for an address)."""
    ids = list(english.translations())
    (ROOT / "build/strings.tsv").write_text(
        "".join(f"{key}\t{n:X}\n" for n, key in enumerate(ids, 1)), encoding="utf-8", newline="\n")
    return {key: n for n, key in enumerate(ids, 1)}


def text_calls(name, old, new, en, pairs, number):
    """[(syscall pc on the disc, [string numbers], label)] of every text call of one module."""
    messages, literals, keys, _ = align.plan(name, list(extract.scenario(name, old)), en, iter(insert.SECRET))
    found, moved = align.walk(old, new, messages, literals, pairs)
    out = []
    for pc, _, sites in found:
        if pc in keys:
            out += [(site, [number[keys[pc].key]], keys[pc].key + (f"+{n}" if n else "")) for n, site in enumerate(sites)]
    spans = {c.pc for c in align.scenes.message_spans(old).values()}
    for call in spc.calls(old):
        if call.pc in spans:
            continue
        rows = [keys[spc.CODE + lit.offset].key for lit in call.literals if spc.CODE + lit.offset in keys]
        if rows:
            out.append((moved[call.pc], [number[r] for r in rows], " ".join(rows)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    unpack.unpack()
    old = extract.members(unpack.TREE / "SCR.NFP")
    tree = unpack.built(DISC)
    new = extract.members(tree / "SCR.NFP")
    system = extract.members(tree / "SYS.NFP")
    engine = hashlib.sha1((tree / extract.EXE).read_bytes())
    for name in sorted(system):
        engine.update(system[name])
    for name in ("BGT", "CHR"):
        engine.update((tree / f"{name}.NFP").read_bytes())
    for file in ("walk.lua", "warp.lua"):
        engine.update((ROOT / "tools/debug" / file).read_bytes())
    pairs = align.font_pairs(system["FNT15X15.DAT"])
    en, number = english.translations(), numbers()
    names = [n.upper().removesuffix(".SPC") for n in a.names] or [n[:-4] for n in sorted(new)]
    todo, key = [], {}
    for name in names:
        calls = text_calls(name + ".SPC", old[name + ".SPC"], new[name + ".SPC"], en, pairs, number)
        if not calls:
            print(name, "has no text")
            continue
        text = "".join(f"{pc:X}\t{','.join(f'{n:X}' for n in ns)}\t{label}\n" for pc, ns, label in calls)
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "map.tsv").write_text(text, encoding="utf-8", newline="\n")
        (folder / "strings.tsv").write_bytes((ROOT / "build/strings.tsv").read_bytes())
        key[name] = hashlib.sha1(engine.digest() + new[name + ".SPC"] + text.encode()).hexdigest()
        todo.append(name)

    def run(name):
        folder = OUT / name
        avoid = []
        while True:
            for shot in folder.glob("*.png"):
                shot.unlink()
            skip = "AVOID={" + ",".join(f"[0x{pc}]=true" for pc, _ in avoid) + "}"
            code = pool.run_cmd([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(DISC),
                                 "--out", str(folder), "--debugger", "--frames", str(FRAMES),
                                 "--script", str(ROOT / "tools/debug/warp.lua"),
                                 "--script", str(ROOT / "tools/debug/walk.lua"),
                                 "--var", f"SCENE='spc:{name}'", "--var", skip,
                                 "--var", f"MAP_FILE={(folder / 'map.tsv').as_posix()!r}"], folder / "run.log", 900)
            problem = f"emulator exit {code}" if code else check(folder)
            hang = re.match(r"STUCK (\w+) at (\w+),", problem or "")
            if not hang or hang[1] in TEXT or hang[2] in [pc for pc, _ in avoid] or len(avoid) >= 12:
                break
            avoid.append((hang[2], hang[1]))
        print(name, problem or "ok", *(f"without {call}@{pc}" for pc, call in avoid), flush=True)
        return 1 if problem else 0

    result = pool.run_pool(todo, run, workers=a.jobs, key=(lambda n: "force" if a.force else key[n]),
                           marker=lambda n: OUT / n / "done", cost=lambda n: len(new[n + ".SPC"]))
    for name in todo:
        if a.force and result[name] == "ok":
            pool.mark(OUT / name / "done", key[name])
    bad = [n for n, r in result.items() if r.startswith("FAIL")]
    print(f"{len(result)} modules: {len(bad)} failed {bad}")
    return 1 if bad else 0


def check(folder):
    """What went wrong in one run, or None."""
    log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    stuck = [x for x in log if x.startswith("STUCK")]
    if stuck or not any(x.startswith("WALKED") for x in log):
        return stuck[0] if stuck else "never reached the end of the module"
    ran = {x.split(" ", 2)[2] for x in log if x.startswith("BOX")}
    missed = [label for label in (r.split("\t")[2] for r in (folder / "map.tsv").read_text(encoding="utf-8").splitlines())
              if label not in ran and not all("_x" in key for key in label.split())]  # "_x": held in a variable
    return f"{len(missed)} text calls never ran: {missed[:5]}" if missed else None


if __name__ == "__main__":
    sys.exit(main())
