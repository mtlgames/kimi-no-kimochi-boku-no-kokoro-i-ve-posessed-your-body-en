"""The build's log of in-place writes, for romdiff.py --writes: what each place held on the clean disc and what was put
there. One file per target under <output>/writes/. Files the build lays out afresh (scripts, DIC.DAT, DIARY.DAT, the
archives) are not logged; tools/verify.py compares their structure instead."""
from collections import defaultdict


class Writes:
    def __init__(self, clean):
        """`clean`: {name: bytes as on the original disc}, copied before anything is changed."""
        self.clean = {name: bytes(data) for name, data in clean.items()}
        self.rows = defaultdict(list)

    def note(self, name, offset, data, writer):
        data = bytes(data)
        was = self.clean[name][offset:offset + len(data)]
        was += b"\xff" * (len(data) - len(was))  # past the end, as romdiff.py counts it
        self.rows[name].append(f"{offset:X} {was.hex()} {data.hex()} {writer}")

    def put(self, name, buffer, offset, data, writer):
        buffer[offset:offset + len(data)] = data
        self.note(name, offset, data, writer)

    def save(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.txt"):
            old.unlink()
        for name, rows in self.rows.items():
            (folder / f"{name}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
