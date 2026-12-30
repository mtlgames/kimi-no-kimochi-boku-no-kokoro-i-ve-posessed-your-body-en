"""Run tools/debug/string_viewer.lua on any set of .SPC string IDs (or custom Shift-JIS strings).

    python -X utf8 tools/debug/view_strings.py --spc A0002014 --ids 0,1,2,3 --out work/qa/viewer
    python -X utf8 tools/debug/view_strings.py --spc C0001012 --range 0:10 --out work/qa/viewer --sheet

IDs are the script's (--ids 30 of A0034008 is row A0034008_0030). The text comes from the selected disc's own SCR.NFP.
On an English disc a long message is several calls: they are matched to the source ID by tools/align.py against the
original and script/*.tsv, shown in order as <id>, <id>+1, .. and the run fails when the disc does not match (built
before a script edit). Voice tags are stripped so headless runs never stall on XA audio. Writes list.tsv, invokes
emu.py --debugger with string_viewer.lua, and optionally builds a contact sheet of the captured pages."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import align  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import spc  # noqa: E402
import unpack  # noqa: E402
from skill import SKILL  # noqa: E402


def disc_messages(spc_name: str, disc: Path) -> dict[int, list[tuple[str, bytes]]]:
    """{source ID: [(label, joined bytes) per message call of the disc]} for one module."""
    name = spc_name.upper().removesuffix(".SPC") + ".SPC"
    base = name[:-4]
    unpack.unpack()
    old = extract.members(unpack.TREE / "SCR.NFP")
    if name not in old:
        raise KeyError(f"{name} is not a script of the game")
    with tempfile.TemporaryDirectory() as tmp:
        unpack.extract(disc, Path(tmp))
        tree = Path(tmp) / "tree"
        new = extract.members(tree / "SCR.NFP")[name]
        font = extract.members(tree / "SYS.NFP")["FNT15X15.DAT"]
    raw = old[name]
    source = [c for c in spc.calls(raw) if c.viewer_id is not None]
    if new.rstrip(b"\0") == raw.rstrip(b"\0"):
        return {c.viewer_id: [(f"{base}_{c.viewer_id:04d}", c.preview())] for c in source}
    entries = [e for e in extract.scenario(name, raw)]
    messages, literals, _, _ = align.plan(name, entries, english.translations(), iter(insert.SECRET))
    try:
        found, moved = align.walk(raw, new, messages, literals, align.font_pairs(font))
    except ValueError as error:
        raise SystemExit(f"{disc.name} does not match the script in {name} (rebuild it): {error}")
    built = {c.pc: c for c in spc.calls(new)}
    groups = {pc: sites for pc, _, sites in found}
    spans = {call.pc: first for first, call in align.scenes.message_spans(raw).items()}
    out = {}
    for c in source:
        sites = groups[spans[c.pc]] if c.pc in spans else [moved[c.pc]]
        label = f"{base}_{c.viewer_id:04d}"
        pages = [(label + (f"+{n}" if n else ""), built[s].preview()) for n, s in enumerate(sites)]
        out[c.viewer_id] = [(k, v) for k, v in pages if v]
    return out


def default_disc() -> Path:
    built = ROOT / "build/kimi_en.cue"
    return built if built.exists() else next((ROOT / "rom").glob("*.cue"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", help="Disc .cue path (defaults to build/kimi_en.cue or rom/*.cue)")
    ap.add_argument("--spc", required=True, help="Script name in SCR.NFP (e.g. A0002014)")
    ap.add_argument("--ids", help="Comma-separated source message IDs (e.g. 0,1,2,3)")
    ap.add_argument("--range", dest="rng", help="Source IDs start:end (e.g. 0:8)")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--frames", type=int, default=3500, help="Frame budget (viewer stops early when done)")
    ap.add_argument("--sheet", action="store_true", help="Build contact sheet of rendered pages")
    a = ap.parse_args(argv)

    disc = Path(a.rom).resolve() if a.rom else default_disc().resolve()
    msgs = disc_messages(a.spc, disc)
    if a.ids:
        ids = [int(i) for i in a.ids.split(",")]
    elif a.rng:
        lo, hi = (int(x) if x else None for x in a.rng.split(":", 1))
        ids = sorted(msgs)[lo:hi]
    else:
        ids = sorted(msgs)[:8]
    missing = [i for i in ids if not msgs.get(i)]
    if missing:
        raise SystemExit(f"{a.spc}: no message with ID {missing}")
    picked = [page for i in ids for page in msgs[i]]

    out_dir = Path(a.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for old_shot in out_dir.glob("v_*.png"):
        old_shot.unlink()
    list_file = out_dir / "list.tsv"
    with list_file.open("w", encoding="utf-8", newline="\n") as f:
        for mid, raw in picked:
            f.write(f"{mid}\t{raw.hex()}\n")

    viewer_lua = (ROOT / "tools/debug/string_viewer.lua").resolve()
    cmd = [
        sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"),
        str(disc), "--out", str(out_dir), "--debugger",
        "--script", str(viewer_lua),
        "--var", f"LIST_FILE={list_file.as_posix()!r}",
        "--frames", str(a.frames),
    ]
    rc = subprocess.call(cmd, cwd=ROOT)
    if rc != 0:
        return rc
    shots = sorted(out_dir.glob("v_*.png"))
    print(f"viewer ok: {len(picked)} strings requested, {len(shots)} page shots in {out_dir}")
    if a.sheet and shots:
        sheet_out = out_dir / "viewer_sheet.png"
        subprocess.check_call([
            sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/sheet.py"),
            *[str(s) for s in shots], "--out", str(sheet_out), "--cols", "2", "--div", "1",
        ], cwd=ROOT)
        print("sheet:", sheet_out)
    return 0 if len(shots) >= len(picked) else 1


if __name__ == "__main__":
    sys.exit(main())
