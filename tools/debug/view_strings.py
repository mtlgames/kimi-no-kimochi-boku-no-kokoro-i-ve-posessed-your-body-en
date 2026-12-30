"""Run tools/debug/string_viewer.lua on any set of .SPC string IDs (or custom Shift-JIS strings).

    python -X utf8 tools/debug/view_strings.py --spc A0002014 --ids 0,1,2,3 --out work/qa/viewer
    python -X utf8 tools/debug/view_strings.py --spc C0001012 --range 0:10 --out work/qa/viewer --sheet

Extracts the requested message blocks from work/disc/tree/SCR.NFP (stripping @V voice tags so headless
runs never stall on XA audio), writes list.tsv, invokes emu.py --debugger with string_viewer.lua,
and optionally builds a contact sheet of the captured pages."""
import argparse
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import nfp  # noqa: E402
from skill import SKILL  # noqa: E402

VOICE_RE = re.compile(rb"@[Vv][^_]{1}_[A-Za-z0-9_]{8}")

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
    total = struct.unpack_from("<I", raw, 4)[0]
    pos = 8
    code = b""
    funcs = {}
    while pos < total + 4:
        tag = raw[pos : pos + 4].decode("ascii")
        if tag == "TERM":
            break
        clen = struct.unpack_from("<I", raw, pos + 4)[0]
        if tag == "CODE":
            code = raw[pos + 14 : pos + 8 + clen]
            pos += 8 + clen
        else:
            p = pos + 8
            while raw[p]:
                e = raw.find(b"\x00", p)
                nm = raw[p:e].decode("ascii")
                p = e + 1
                while True:
                    o = struct.unpack_from("<I", raw, p)[0]
                    p += 4
                    if o == 0:
                        break
                    if tag == "FUNC":
                        funcs[o] = nm
            pos = p + 1

    # Walk code collecting inline strings and message call groups
    pc = 0
    strs = {}
    pending_args = []
    messages = []
    base = spc_name[:-4]
    while pc < len(code):
        op = code[pc]
        pc += 1
        if op == 0x10:
            slen = struct.unpack_from("<H", code, pc)[0]
            pc += 2
            strs[pc] = code[pc : pc + slen].rstrip(b"\x00")
            pc += slen
        elif op == 0x15:
            cnt = code[pc + 1]
            pc += 2 + cnt * 8
        elif op == 0x22:
            off = struct.unpack_from("<I", code, pc + 1)[0]
            if off in strs:
                pending_args.append(strs[off])
            pc += 5
        elif op == 0x80:
            fn = funcs.get(pc, "")
            if fn == "message" and pending_args:
                # Filter out standalone @V voice tags; join lines with \n (0x0A)
                lines = []
                for s in pending_args:
                    s2 = VOICE_RE.sub(b"", s)
                    if s2:
                        lines.append(s2)
                if lines:
                    msg_id = f"{base}_{len(messages):04d}"
                    messages.append((msg_id, b"\x0a".join(lines)))
            pending_args = []
            pc += 4
        elif op == 0x8F:
            break
        else:
            pc += OP_SZ[op]
    return messages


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

    msgs = extract_spc_messages(a.spc, ROOT / "work/disc/tree/SCR.NFP")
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

    disc = Path(a.rom).resolve() if a.rom else default_disc().resolve()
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
