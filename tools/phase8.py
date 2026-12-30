"""Phase 8 gate: the English build in the emulator.

    python -X utf8 tools/phase8.py

- it boots to the name entry (tools/smoke.py);
- every string was shown on screen, or docs/text_unshown.tsv says why it can't be (logs of tools/walk.py, tools/menus.py);
- the choice boxes are centred (tools/centre.py);
- every contact sheet was made from the present build and has a current ok/fixed verdict from the visual review;
- the story verdicts still hold for the present text.

It reads the results of the tour and doesn't run it. After a rebuild: tools/walk.py, tools/menus.py, tools/pictures.py,
tools/qa_sheets.py, then `python -X utf8 tools/phase8.py --review` (registers the sheets and sends the changed ones to codex)."""
import subprocess
import sys
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
SCRIPTS = Path(SKILL) / "scripts"
QA, STORY = "work/qa", "work/qa/story"
AGENT, BATCH, JOBS = "codex", 8, 5
STEPS = [
    ["tools/smoke.py"],
    [SCRIPTS / "textcover.py", QA, "build/strings.tsv", "--waive", "docs/text_unshown.tsv"],
    ["tools/centre.py"],
    [SCRIPTS / "qa_gate.py", "check", f"{QA}/manifest.tsv", f"{QA}/verdicts"],
    [SCRIPTS / "qa_gate.py", "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"],
]


def command(args):
    run = subprocess.run(PY + [str(a) for a in args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    text = (run.stdout + run.stderr).strip()
    print(f"[{'FAILED' if run.returncode else 'ok'}] {' '.join(Path(str(a)).name for a in args[:2])}: "
          f"{text[-3000:] if run.returncode else text.splitlines()[-1]}", flush=True)
    return run.returncode != 0


def review():
    gate, chunks = SCRIPTS / "qa_gate.py", ROOT / QA / "chunks"
    for old in chunks.glob("*.txt"):
        old.unlink()
    if command([gate, "init", f"{QA}/manifest.tsv", f"{QA}/tour", "--glob", "*sheet*.png", "--build", "build/kimi_en.bin"]) \
            or command([gate, "todo", f"{QA}/manifest.tsv", f"{QA}/verdicts", "--size", "40", "--out-dir", str(chunks)]):
        return 1
    todo = sorted(str(c) for c in chunks.glob("*.txt"))
    return subprocess.call(PY + [str(SCRIPTS / "vqa.py"), AGENT, *todo, "--verdicts", f"{QA}/verdicts",
                                 "--brief", "docs/visual-qa-brief.md", "--glossary", "glossary.md",
                                 "--batch", str(BATCH), "--jobs", str(JOBS)], cwd=ROOT) if todo else 0


def main():
    if sys.argv[1:] == ["--review"]:
        return review()
    return 1 if sum(command(args) for args in STEPS) else 0


if __name__ == "__main__":
    sys.exit(main())
