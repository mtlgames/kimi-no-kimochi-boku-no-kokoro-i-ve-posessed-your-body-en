"""Independent reviews of translated batches through the review agent, several at a time.

    python -X utf8 tools/review.py b001-b003 b004-b006 ... [--jobs 4]    batch review, work/review/<name>.md
    python -X utf8 tools/review.py --story [CHAPTER ..]    [--jobs 4]    story pass: work/qa/story/reports/<chapter>.md and
                                                                         verdicts/<chapter>.tsv; default: every chapter
                                                                         with no ok verdict on its present text
"""
import argparse
import hashlib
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
STORY = ROOT / "work" / "qa" / "story"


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


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def story(chapter):
    """Reviews a frozen copy of the chapter, then writes its verdict with the copy's hash: `id, verdict, note, sha1`.
    tools/phase6.py takes a verdict only for the text it was given on."""
    brief = (ROOT / "docs" / "story-reviewer-brief.md").read_text(encoding="utf-8")
    source, frozen = STORY / "chapters" / f"{chapter}.txt", STORY / "reviewed" / f"{chapter}.txt"
    report, verdict = STORY / "reports" / f"{chapter}.md", STORY / "verdicts" / f"{chapter}.tsv"
    frozen.parent.mkdir(parents=True, exist_ok=True)
    frozen.write_bytes(source.read_bytes())
    entries = re.search(r"## END - (\d+) entries\s*$", frozen.read_text(encoding="utf-8"))[1]
    text = ask(f"{brief}\n\n# Dispatch\nChapter file: {frozen.relative_to(ROOT).as_posix()} "
               f"(read it in parts of at most 250 lines until its end).", report)
    if text.startswith("FAILED"):
        return chapter, text
    if entries not in text:
        return chapter, f"FAILED: the report does not state the {entries} entries of the chapter"
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "qa_gate.py"), "verdict", str(report),
                          str(verdict)], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    if run.returncode:
        return chapter, f"FAILED: {run.stdout}"
    line = verdict.read_text(encoding="utf-8").rstrip("\n")
    verdict.write_text(f"{line}\t{sha1(frozen)}\n", encoding="utf-8", newline="\n")
    return chapter, text


def pending():
    """Chapters with no ok verdict on their present text."""
    out = []
    for path in sorted((STORY / "chapters").glob("*.txt")):
        verdict = STORY / "verdicts" / f"{path.stem}.tsv"
        cells = verdict.read_text(encoding="utf-8").strip().split("\t") if verdict.exists() else []
        if len(cells) != 4 or cells[1] != "ok" or cells[3] != sha1(path):
            out.append(path.stem)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="*")
    ap.add_argument("--story", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    failed = 0
    if args.story:  # list the present text first: qa_gate.py takes only verdicts newer than a chapter's last change
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "qa_gate.py"), "init",
                        str(STORY / "manifest.tsv"), str(STORY / "chapters"), "--glob", "*.txt"], check=True, cwd=ROOT)
    items = args.items or (pending() if args.story else ap.error("name the batches"))
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, text in pool.map(story if args.story else batch, items):
            failed += text.startswith("FAILED")
            last = text if text.startswith("FAILED") else text.strip().splitlines()[-1]
            print(f"{name}: {len(re.findall(r'^[-*] ', text, re.M))} lines; {last[:200]}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
