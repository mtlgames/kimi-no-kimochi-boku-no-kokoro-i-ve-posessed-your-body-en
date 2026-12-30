"""Phase 6 gate: the whole script passes lint, every story chapter has an ok verdict given on exactly the text the script
makes today, every surveyed image is redrawn and fits, every surveyed movie caption has its timed English.

    python -X utf8 tools/phase6.py"""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work" / "qa" / "story"
STEPS = [
    ["tools/batches.py", "lint"],
    ["tools/batches.py", "check"],
    ["tools/gfx.py", "--check"],
    ["tools/movie.py", "--check"],
    ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
]


def current(fresh, story):
    """Problems of the saved chapters, manifest and verdicts under `story`, against chapters just made from the script."""
    want = {p.stem: hashlib.sha1(p.read_bytes()).hexdigest() for p in sorted(fresh.glob("*.txt"))}
    saved = {p.stem: hashlib.sha1(p.read_bytes()).hexdigest() for p in (story / "chapters").glob("*.txt")}
    lines = (story / "manifest.tsv").read_text(encoding="utf-8").splitlines() if (story / "manifest.tsv").exists() else []
    listed = {cells[0]: cells[2] for cells in (line.split("\t") for line in lines) if len(cells) > 2}
    bad = [] if want else ["the script makes no chapters"]
    for name in sorted(set(saved) | set(listed) | set(want)):
        if name not in want:
            bad.append(f"{name}: the script no longer makes this chapter")
            continue
        if saved.get(name) != want[name]:
            bad.append(f"{name}: the saved chapter is not today's text")
        if listed.get(name) != want[name]:
            bad.append(f"{name}: the manifest does not list today's text")
        verdict = story / "verdicts" / f"{name}.tsv"
        cells = verdict.read_text(encoding="utf-8").strip().split("\t") if verdict.exists() else []
        if len(cells) != 4 or cells[0] != name or cells[1] != "ok":
            bad.append(f"{name}: no ok verdict with the hash of the reviewed text (tools/review.py --story)")
        elif cells[3] != want[name]:
            bad.append(f"{name}: changed since its review")
    return bad


def main():
    runs = [subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8") for step in STEPS]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        made = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters", "--out", tmp], cwd=ROOT,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        bad = current(Path(tmp), STORY) if made.returncode == 0 else [made.stdout.strip()]
    failed += bool(bad)
    print(f"[{'FAILED' if bad else 'ok'}] every verdict was given on today's text\n" + "".join(f"{b}\n" for b in bad))
    for step, run in zip(STEPS, runs, strict=True):
        out = run.communicate()[0].strip()
        failed += run.returncode != 0
        print(f"[{'ok' if run.returncode == 0 else 'FAILED'}] {' '.join(step)}\n{out}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
