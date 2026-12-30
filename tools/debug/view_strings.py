"""Run tools/debug/string_viewer.lua on any set of .SPC string IDs (or custom Shift-JIS strings).

    python -X utf8 tools/debug/view_strings.py --spc A0002014 --ids 0,1,2,3 --out work/qa/viewer
    python -X utf8 tools/debug/view_strings.py --spc C0001012 --range 0:10 --out work/qa/viewer --sheet

Extracts messages from SCR.NFP beside the cue, else work/disc/tree/SCR.NFP (stripping @V voice tags so headless
runs never stall on XA audio), writes list.tsv, invokes emu.py --debugger with string_viewer.lua,
and optionally builds a contact sheet of the captured pages."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import nfp  # noqa: E402
import spc  # noqa: E402
from skill import SKILL  # noqa: E402


def extract_spc_messages(spc_name: str, scr_path: Path) -> list[tuple[str, bytes]]:
    """Return [(id, joined_bytes)] for every SYSCALL message block in spc_name."""
    if not spc_name.upper().endswith(".SPC"):
        spc_name = spc_name.upper() + ".SPC"
    scr_data = scr_path.read_bytes()
    scr_map = {n.upper(): (st, sz) for n, st, sz in nfp.entries(scr_data)}
    if spc_name not in scr_map:
        raise KeyError(f"{spc_name} not found in {scr_path}")
    st, sz = scr_map[spc_name]
    raw = scr_data[st * 2048 : (st + sz) * 2048]
    base = spc_name[:-4]
    return [(f"{base}_{call.viewer_id:04d}", call.preview())
            for call in spc.calls(raw) if call.viewer_id is not None]


def default_disc() -> Path:
    built = ROOT / "build/kimi_en.cue"
    return built if built.exists() else next((ROOT / "rom").glob("*.cue"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", help="Disc .cue path (defaults to build/kimi_en.cue or rom/*.cue)")
    ap.add_argument("--spc", required=True, help="Script name in SCR.NFP (e.g. A0002014)")
    ap.add_argument("--ids", help="Comma-separated 0-based message indices (e.g. 0,1,2,3)")
    ap.add_argument("--range", dest="rng", help="Slice start:end of message indices (e.g. 0:8)")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--frames", type=int, default=3500, help="Frame budget (viewer stops early when done)")
    ap.add_argument("--sheet", action="store_true", help="Build contact sheet of rendered pages")
    a = ap.parse_args(argv)

    disc = Path(a.rom).resolve() if a.rom else default_disc().resolve()
    archive = disc.parent / "SCR.NFP"
    msgs = extract_spc_messages(a.spc, archive if archive.exists() else ROOT / "work/disc/tree/SCR.NFP")
    if a.ids:
        picked = [msgs[int(i)] for i in a.ids.split(",")]
    elif a.rng:
        lo, hi = (int(x) if x else None for x in a.rng.split(":", 1))
        picked = msgs[lo:hi]
    else:
        picked = msgs[:8]

    out_dir = Path(a.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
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
