"""Independent reviews of translated batches through the review agent, several at a time.

    python -X utf8 tools/review.py b001-b003 b004-b006 ... [--jobs 4]    batch review, work/review/<name>.md
    python -X utf8 tools/review.py --story 01 02 ...       [--jobs 4]    story pass, work/qa/story/reports/<n>.md
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

AGENT = "codex"
OUT = ROOT / "work" / "review"


def batches(spec):
    """b001-b003 or b057,b058,b061 -> batch names."""
    out = []
    for part in spec.split(","):
        ends = [int(n) for n in re.findall(r"b(\d+)", part)]
        out += [f"b{n:03d}" for n in range(ends[0], ends[-1] + 1)]
    return out


def ask(prompt, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), AGENT,
                          "--out", str(out)], input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    text = out.read_text(encoding="utf-8") if out.exists() else ""
    if run.returncode or not text:
        return f"FAILED ({run.returncode}): {run.stderr[-400:]}"
    return text


def batch(spec):
    pairs = OUT / f"{spec}.txt"
    pairs.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", *batches(spec), "--out", str(pairs)],
                   check=True, cwd=ROOT, capture_output=True)
    brief = (ROOT / "docs" / "reviewer-brief.md").read_text(encoding="utf-8")
    text = ask(f"{brief}\n\n# Dispatch\nPairs file: {pairs.relative_to(ROOT).as_posix()} "
               f"(read it in parts of at most 250 lines until its END line).", OUT / f"{spec}.md")
    return spec, text


def story(chapter):
    brief = (ROOT / "docs" / "story-reviewer-brief.md").read_text(encoding="utf-8")
    source = ROOT / "work" / "qa" / "story" / "chapters" / f"{chapter}.txt"
    text = ask(f"{brief}\n\n# Dispatch\nChapter file: {source.relative_to(ROOT).as_posix()} "
               f"(read it in parts of at most 250 lines until its end).",
               ROOT / "work" / "qa" / "story" / "reports" / f"{chapter}.md")
    return chapter, text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="+")
    ap.add_argument("--story", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, text in pool.map(story if args.story else batch, args.items):
            failed += text.startswith("FAILED")
            last = text if text.startswith("FAILED") else text.strip().splitlines()[-1]
            print(f"{name}: {len(re.findall(r'^[-*] ', text, re.M))} lines; {last[:200]}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
