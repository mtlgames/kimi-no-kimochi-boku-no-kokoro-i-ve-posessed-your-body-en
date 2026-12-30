"""Turn review reports into a fix file: every finding's suggested English, by severity.

    python -X utf8 tools/findings.py work/review/b001-b003.md .. --out work/review/fix.tsv [--skip ID ..] [--minor]

Prints each change as `id | now | suggested`; findings with no usable suggestion are listed for hand work. Apply the
file with `tools/batches.py fix`, which runs the normal checks."""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID = r"[A-Z_][A-Z0-9_]*_[sx]?[0-9A-F]{4}|(?:DIC|DIARY|PROF|SCHEDULE|STEST)_\d{4}|EXE_[0-9A-F]+"


def current():
    out = {}
    for name in ("scenario.tsv", "system.tsv"):
        for line in (ROOT / "script" / name).read_text(encoding="utf-8").splitlines()[1:]:
            cells = line.split("\t")
            out[cells[0]] = cells[4]
    return out


def findings(text):
    """(severity, id, whole line, suggested English or None)."""
    severity = None
    for line in text.splitlines():
        head = re.match(r"#+\s*\**(Critical|Important|Minor|Assessment)", line)
        if head:
            severity = head[1]
            continue
        m = re.match(rf"\s*(?:[-*]\s+)?\**`?({ID})`?\**\s", line)
        if not m or severity in (None, "Assessment"):
            continue
        quoted = re.search(r"`([^`]+)`\s*\.?\s*$", line)
        yield severity, m[1], line, quoted[1].strip() if quoted and quoted[1] != m[1] else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--minor", action="store_true", help="Minor findings only (default: Critical and Important only)")
    args = ap.parse_args()
    now, fixes, hand = current(), {}, []
    for report in args.reports:
        for severity, key, line, text in findings(Path(report).read_text(encoding="utf-8")):
            if (severity == "Minor") != args.minor or key in args.skip:
                continue
            if key not in now or not text or re.search(r"[぀-ヿ一-鿿]", text):
                hand.append(line)
                continue
            fixes[key] = text
            print(f"{key} | {now[key]}\n    -> {text}")
    Path(args.out).write_text("".join(f"{k}\t{v}\n" for k, v in fixes.items()), encoding="utf-8", newline="\n")
    print(f"\n{len(fixes)} fixes in {args.out}; {len(hand)} for hand work")
    print("\n".join(hand))
    return 0


if __name__ == "__main__":
    sys.exit(main())
