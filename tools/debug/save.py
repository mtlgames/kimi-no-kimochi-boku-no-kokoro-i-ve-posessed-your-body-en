"""PS1 memory card save editor for Kimi no Kimochi, Boku no Kokoro (SLPS-02271).

    python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
    python -X utf8 tools/debug/save.py verify work/saves/base.mcd
    python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/midgame.mcd --day 15 --wday 3 --time 2 --unlock-all

Always starts from a genuine game-written memory card (never zeros) and recomputes all
game checksums (0x8007AA2C: XOR byte + u32 byte sum) and PS1 directory frame XORs."""
import argparse
import struct
import sys
from pathlib import Path

MCD_SIZE = 131072
BLOCK_SIZE = 0x2000
FRAME_SIZE = 0x80
SLOT_SIZE = 0x468
GAME_ID = b"BISLPS-02271"

OFF_LAST_SLOT = 0x204
OFF_SLOT_USED = 0x208      # 3 * u32
OFF_CLEAR_USED = 0x214     # u32
OFF_XOR_HDR0 = 0x218       # u8 (checksum of 0x000..0x200)
OFF_XOR_SLOTS = 0x219      # 3 * u8 (checksums of slots 0..2)
OFF_SUM_HDR0 = 0x21C       # u32 (sum of 0x000..0x200)
OFF_SUM_SLOTS = 0x220      # 3 * u32 (sums of slots 0..2)
OFF_CLEAR_SLOT = 0x22C     # 0x468 bytes (system/memories clear slot)
OFF_XOR_DIR = 0x694        # u8 (checksum of 0x200..0x22C)
OFF_SUM_DIR = 0x698        # u32 (sum of 0x200..0x22C)
OFF_SLOTS_BASE = 0x69C     # 3 * 0x468 bytes (slots 0, 1, 2)


def game_cksum(data: bytes | bytearray) -> tuple[int, int]:
    """Matches SLPS_022.71 0x8007AA2C -> 0x8001C88C (XOR8) + 0x8001C914 (SUM32)."""
    x = 0
    s = 0
    for b in data:
        x ^= b
        s = (s + b) & 0xFFFFFFFF
    return x & 0xFF, s


def find_game_block(mcd: bytes | bytearray) -> int:
    """Return the 1-based PS1 memory card block index (1..15) holding BISLPS-02271."""
    if len(mcd) != MCD_SIZE:
        raise ValueError(f"Expected {MCD_SIZE}-byte PS1 .mcd, got {len(mcd)}")
    for blk in range(1, 16):
        off = blk * FRAME_SIZE
        state = struct.unpack_from("<I", mcd, off)[0]
        if state == 0x51 and mcd[off + 0x0A : off + 0x0A + len(GAME_ID)] == GAME_ID:
            return blk
    raise ValueError(f"{GAME_ID.decode()} save block not found in memory card")


def fix_dir_xor(mcd: bytearray, blk: int) -> None:
    """Recompute the PS1 memory card directory frame XOR byte (offset +0x7F)."""
    off = blk * FRAME_SIZE
    x = 0
    for b in mcd[off : off + FRAME_SIZE - 1]:
        x ^= b
    mcd[off + FRAME_SIZE - 1] = x & 0xFF


def fix_block_checksums(blk: bytearray) -> None:
    """Recompute all SLPS_022.71 checksums inside the 8192-byte save block (matches 0x8007D878)."""
    x0, s0 = game_cksum(blk[0x000:0x200])
    blk[OFF_XOR_HDR0] = x0
    struct.pack_into("<I", blk, OFF_SUM_HDR0, s0)
    for slot in range(3):
        used = struct.unpack_from("<I", blk, OFF_SLOT_USED + slot * 4)[0]
        if used:
            off = OFF_SLOTS_BASE + slot * SLOT_SIZE
            xs, ss = game_cksum(blk[off : off + SLOT_SIZE])
            blk[OFF_XOR_SLOTS + slot] = xs
            struct.pack_into("<I", blk, OFF_SUM_SLOTS + slot * 4, ss)
        else:
            blk[OFF_XOR_SLOTS + slot] = 0
            struct.pack_into("<I", blk, OFF_SUM_SLOTS + slot * 4, 0)
    xh, sh = game_cksum(blk[0x200:0x22C])
    blk[OFF_XOR_DIR] = xh
    struct.pack_into("<I", blk, OFF_SUM_DIR, sh)


def verify_mcd(mcd: bytes | bytearray) -> list[str]:
    """Return a list of error strings (empty if valid)."""
    errs = []
    blk_idx = find_game_block(mcd)
    # Check PS1 dir frame XOR
    dir_off = blk_idx * FRAME_SIZE
    dx = 0
    for b in mcd[dir_off : dir_off + FRAME_SIZE - 1]:
        dx ^= b
    if dx != mcd[dir_off + FRAME_SIZE - 1]:
        errs.append(f"PS1 directory frame {blk_idx} XOR mismatch: calc={dx:#04x} stored={mcd[dir_off + FRAME_SIZE - 1]:#04x}")
    blk = mcd[blk_idx * BLOCK_SIZE : (blk_idx + 1) * BLOCK_SIZE]
    if blk[:2] != b"SC":
        errs.append(f"Bad PS1 save magic: {blk[:2]!r}")
    x0, s0 = game_cksum(blk[0x000:0x200])
    if (x0, s0) != (blk[OFF_XOR_HDR0], struct.unpack_from("<I", blk, OFF_SUM_HDR0)[0]):
        errs.append("Header (0x000..0x200) checksum mismatch")
    for slot in range(3):
        used = struct.unpack_from("<I", blk, OFF_SLOT_USED + slot * 4)[0]
        if used:
            off = OFF_SLOTS_BASE + slot * SLOT_SIZE
            xs, ss = game_cksum(blk[off : off + SLOT_SIZE])
            st = (blk[OFF_XOR_SLOTS + slot], struct.unpack_from("<I", blk, OFF_SUM_SLOTS + slot * 4)[0])
            if (xs, ss) != st:
                errs.append(f"Slot {slot} checksum mismatch: calc={xs:#04x}/{ss:#010x} stored={st[0]:#04x}/{st[1]:#010x}")
    xh, sh = game_cksum(blk[0x200:0x22C])
    if (xh, sh) != (blk[OFF_XOR_DIR], struct.unpack_from("<I", blk, OFF_SUM_DIR)[0]):
        errs.append("Directory header (0x200..0x22C) checksum mismatch")
    return errs


def decode_slot(slot_bytes: bytes | bytearray) -> dict:
    ending_cnt, load_flag, end_flag, newgame_flag = struct.unpack_from("<4I", slot_bytes, 0x00)
    month, day, wday, time_slot = struct.unpack_from("<4H", slot_bytes, 0x10)
    scrname = slot_bytes[0x22:0x32].split(b"\x00", 1)[0].decode("ascii", errors="replace")
    firstname = slot_bytes[0x32:0x42].split(b"\x00", 1)[0].decode("shift_jis", errors="replace")
    familyname = slot_bytes[0x42:0x52].split(b"\x00", 1)[0].decode("shift_jis", errors="replace")
    map_id = struct.unpack_from("<I", slot_bytes, 0x54)[0]
    gvar = list(struct.unpack_from("<48I", slot_bytes, 0x98))
    return {
        "ending_cnt": ending_cnt, "load_flag": load_flag, "end_flag": end_flag, "newgame_flag": newgame_flag,
        "month": month, "day": day, "wday": wday, "time_slot": time_slot,
        "scrname": scrname, "familyname": familyname, "firstname": firstname, "map_id": map_id,
        "var_day": gvar[0x2A], "var_time": gvar[0x2B], "var_wday": gvar[0x2C], "var_ending": gvar[4],
    }


def write_fixed_str(buf: bytearray, off: int, max_len: int, text: str, encoding: str = "shift_jis") -> None:
    enc = text.encode(encoding)
    if len(enc) >= max_len:
        raise ValueError(f"{text!r} encodes to {len(enc)} bytes (max {max_len - 1})")
    buf[off : off + max_len] = b"\x00" * max_len
    buf[off : off + len(enc)] = enc


def edit_slot(slot: bytearray, *, day=None, wday=None, time_slot=None, scrname=None,
              family=None, first=None, map_id=None, vars_kv=(), flags_kv=(), unlock_all=False) -> None:
    if day is not None:
        struct.pack_into("<H", slot, 0x12, day)
        struct.pack_into("<I", slot, 0x98 + 0x2A * 4, day)
    if wday is not None:
        struct.pack_into("<H", slot, 0x14, wday)
        struct.pack_into("<I", slot, 0x98 + 0x2C * 4, wday)
    if time_slot is not None:
        struct.pack_into("<H", slot, 0x16, time_slot)
        struct.pack_into("<I", slot, 0x98 + 0x2B * 4, time_slot)
    if scrname is not None:
        write_fixed_str(slot, 0x22, 16, scrname, "ascii")
    if first is not None:
        write_fixed_str(slot, 0x32, 16, first, "shift_jis")
    if family is not None:
        write_fixed_str(slot, 0x42, 16, family, "shift_jis")
    if map_id is not None:
        struct.pack_into("<I", slot, 0x54, map_id)
    for k, v in vars_kv:
        if not (0 <= k < 48):
            raise ValueError(f"var index {k} out of range 0..47")
        struct.pack_into("<I", slot, 0x98 + k * 4, v & 0xFFFFFFFF)
    for k, v in flags_kv:
        if not (0x30 <= k < 0x230):
            raise ValueError(f"bool flag index {k:#x} out of range 0x30..0x22F")
        bit_idx = k - 0x30
        word_off = 0x158 + (bit_idx >> 5) * 4
        w = struct.unpack_from("<I", slot, word_off)[0]
        if v:
            w |= 1 << (bit_idx & 31)
        else:
            w &= ~(1 << (bit_idx & 31))
        struct.pack_into("<I", slot, word_off, w)
    if unlock_all:
        # Unlock all met flags, script-seen bits, dictionary, schedule, diary entries, CG gallery, endings
        for off, cnt in [(0x198, 2), (0x1A0, 32), (0x220, 32), (0x2A0, 8), (0x434, 8), (0x454, 1)]:
            for i in range(cnt):
                struct.pack_into("<I", slot, off + i * 4, 0xFFFFFFFF)
        for i in range(93):
            struct.pack_into("<I", slot, 0x2C0 + i * 4, i + 1)
        struct.pack_into("<I", slot, 0x00, 15)  # g_endingcnt


def parse_kv(items: list[str]) -> list[tuple[int, int]]:
    out = []
    for item in items:
        k, v = item.split("=", 1)
        out.append((int(k, 0), int(v, 0)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Print decoded save slots and checksum status")
    p_ins.add_argument("card")

    p_ver = sub.add_parser("verify", help="Verify memory card and game checksums (exit 0 if valid)")
    p_ver.add_argument("card")

    p_ed = sub.add_parser("edit", help="Edit a game-written memory card and recompute all checksums")
    p_ed.add_argument("base", help="Input game-written .mcd")
    p_ed.add_argument("out", help="Output .mcd")
    p_ed.add_argument("--slot", type=int, default=0, choices=[0, 1, 2], help="Save slot to edit (default 0)")
    p_ed.add_argument("--day", type=int, help="September day (1..30)")
    p_ed.add_argument("--wday", type=int, help="Weekday (0=Sun..6=Sat)")
    p_ed.add_argument("--time", type=int, help="Time slot (0=Night 1=Morning 2=Lunch Break 3=After School 4=Evening 5=Noon)")
    p_ed.add_argument("--scrname", help="Target script name (e.g. _MAP_SYS)")
    p_ed.add_argument("--family", help="Protagonist family name (Shift-JIS)")
    p_ed.add_argument("--first", help="Protagonist first name (Shift-JIS)")
    p_ed.add_argument("--map-id", type=int, help="Map ID")
    p_ed.add_argument("--var", action="append", default=[], help="Set g_grbvar IDX=VAL (repeatable)")
    p_ed.add_argument("--flag", action="append", default=[], help="Set g_grbbool IDX=0|1 (0x30..0x22F)")
    p_ed.add_argument("--unlock-all", action="store_true", help="Unlock all dictionary, diary, schedule, gallery, endings")
    p_ed.add_argument("--copy-to-clear", action="store_true", help="Also copy edited slot into clear/system slot (0x22C)")

    a = ap.parse_args(argv)
    if a.cmd == "inspect":
        mcd = Path(a.card).read_bytes()
        blk_idx = find_game_block(mcd)
        errs = verify_mcd(mcd)
        print(f"{a.card}: block {blk_idx}, checksums={'OK' if not errs else 'FAIL: ' + '; '.join(errs)}")
        blk = mcd[blk_idx * BLOCK_SIZE : (blk_idx + 1) * BLOCK_SIZE]
        for s in range(3):
            used = struct.unpack_from("<I", blk, OFF_SLOT_USED + s * 4)[0]
            if used:
                info = decode_slot(blk[OFF_SLOTS_BASE + s * SLOT_SIZE : OFF_SLOTS_BASE + (s + 1) * SLOT_SIZE])
                print(f"  slot {s}: {info}")
            else:
                print(f"  slot {s}: empty")
        return 0 if not errs else 1

    if a.cmd == "verify":
        mcd = Path(a.card).read_bytes()
        errs = verify_mcd(mcd)
        if errs:
            for e in errs:
                print("FAIL:", e)
            return 1
        print("OK:", a.card)
        return 0

    if a.cmd == "edit":
        mcd = bytearray(Path(a.base).read_bytes())
        blk_idx = find_game_block(mcd)
        blk_off = blk_idx * BLOCK_SIZE
        blk = bytearray(mcd[blk_off : blk_off + BLOCK_SIZE])
        slot_off = OFF_SLOTS_BASE + a.slot * SLOT_SIZE
        # If editing an empty slot, seed from slot 0
        if struct.unpack_from("<I", blk, OFF_SLOT_USED + a.slot * 4)[0] == 0:
            blk[slot_off : slot_off + SLOT_SIZE] = blk[OFF_SLOTS_BASE : OFF_SLOTS_BASE + SLOT_SIZE]
            struct.pack_into("<I", blk, OFF_SLOT_USED + a.slot * 4, 1)
        slot = bytearray(blk[slot_off : slot_off + SLOT_SIZE])
        edit_slot(
            slot,
            day=a.day, wday=a.wday, time_slot=a.time, scrname=a.scrname,
            family=a.family, first=a.first, map_id=a.map_id,
            vars_kv=parse_kv(a.var), flags_kv=parse_kv(a.flag),
            unlock_all=a.unlock_all,
        )
        blk[slot_off : slot_off + SLOT_SIZE] = slot
        struct.pack_into("<I", blk, OFF_LAST_SLOT, a.slot)
        if a.copy_to_clear:
            blk[OFF_CLEAR_SLOT : OFF_CLEAR_SLOT + SLOT_SIZE] = slot
            struct.pack_into("<I", blk, OFF_CLEAR_USED, 1)
        fix_block_checksums(blk)
        mcd[blk_off : blk_off + BLOCK_SIZE] = blk
        fix_dir_xor(mcd, blk_idx)
        errs = verify_mcd(mcd)
        if errs:
            sys.exit("Internal checksum error: " + "; ".join(errs))
        out_p = Path(a.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(mcd)
        print("Wrote", a.out, decode_slot(slot))
        return 0


if __name__ == "__main__":
    sys.exit(main())
