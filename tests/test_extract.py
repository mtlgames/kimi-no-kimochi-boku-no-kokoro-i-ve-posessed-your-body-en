"""Phase 4 gate. Read the TSVs and a fresh unpack of the SHA-1 checked source disc."""
import re
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import extract  # noqa: E402
import spc  # noqa: E402
import unpack  # noqa: E402


class Extraction(unittest.TestCase):
    def test_script_relocation(self):
        for name, raw in self.sources.items():
            if not name.endswith(".SPC"):
                continue
            self.assertEqual(spc.rewrite(raw, {}).ljust(len(raw), b"\0"), raw, name)
            before = spc.calls(raw)
            changes = {spc.CODE + t.offset: b"test relocation" for c in before for t in c.literals}
            after = spc.calls(spc.rewrite(raw, changes))
            self.assertEqual([c.function for c in before], [c.function for c in after])
            self.assertEqual([t.raw for c in after for t in c.literals],
                             [b"test relocation"] * len(changes))

    @classmethod
    def setUpClass(cls):
        check_rom.check()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        unpack.extract(next((ROOT / "rom").glob("*.cue")), Path(tmp.name))
        tree = Path(tmp.name) / "tree"
        cls.entries = list(extract.entries(tree))
        cls.sources = extract.members(tree / "SCR.NFP")
        cls.sources.update({name: raw for name, raw in extract.members(tree / "SYS.NFP").items()
                            if name.endswith(".DAT") and not name.startswith("FNT")})
        cls.sources[extract.EXE] = (tree / extract.EXE).read_bytes()
        cls.spans = defaultdict(list)
        for entry in cls.entries:
            for offset, raw in entry.parts:
                cls.spans[entry.source].append((offset, offset + len(raw)))

    def test_source_rows_and_roundtrip(self):
        # Compare every committed field except the mutable English translation.
        rows = {}
        for name, header in extract.headers().items():
            lines = (ROOT / "script" / name).read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0].split("\t"), list(header))
            rows[name] = iter(lines[1:])
        ids = set()
        for entry in self.entries:
            self.assertNotIn(entry.key, ids)
            ids.add(entry.key)
            fields = next(rows[entry.file], "").split("\t")
            self.assertEqual(len(fields), len(extract.headers()[entry.file]), entry.key)
            if not entry.data:
                fields[4] = ""
            self.assertEqual(fields, entry.fields(), entry.key)
            parts = fields[3].split(extract.LINE)
            for text, (offset, original) in zip(parts, entry.parts, strict=True):
                encoded = entry.codec.encode(text)
                disc = self.sources[entry.source]
                self.assertEqual(encoded, disc[offset:offset+len(original)], entry.key)
        for name, it in rows.items():
            self.assertIsNone(next(it, None), name)
        self.assertEqual(Counter(e.file for e in self.entries),
                         {"scenario.tsv": 11562, "system.tsv": 1071, "data.tsv": 3777})

    def test_all_inline_targets(self):
        # Independent of opcode sizes, relocations, call names and VM control flow.
        # Find unaligned LEA instructions pointing at a length-prefixed literal
        # ending immediately before the LEA. Include empty and ASCII-only strings.
        counts = Counter()
        for name, raw in self.sources.items():
            if not name.endswith(".SPC"):
                continue
            targets = []
            for m in re.finditer(b"\x22", raw):
                site = m.start()
                if site + 6 > len(raw):
                    continue
                p = 22 + int.from_bytes(raw[site+2:site+6], "little")
                if 25 <= p < site and raw[p-3] == 0x10 and int.from_bytes(raw[p-2:p], "little") == site-p:
                    self.assertEqual(raw[site-1], 0, name)
                    targets.append((p, site-1))
                    counts["ascii" if raw[p:site-1].isascii() else "sjis"] += 1
            self.assertEqual(targets, sorted(self.spans.get(name, [])), name)
            counts["files"] += 1
        self.assertEqual(counts, {"files": 256, "ascii": 14082, "sjis": 27977})

    def test_text_ranges(self):
        expected = {
            "DIC.DAT": (366, 47580), "DIARY.DAT": (450, 51922), "PROF.DAT": (66, 16632),
            "SCHEDULE.DAT": (36, 576), "STEST.DAT": (110, 1539), "KANJI.DAT": (60, 15548),
            extract.EXE: (90, 1907),
        }
        for name, (count, size) in expected.items():
            spans = self.spans[name]
            self.assertEqual((len(spans), sum(b-a for a, b in spans)), (count, size), name)
        self.assertEqual(sum(b-a for spans in self.spans.values() for a, b in spans), 1010450)
        self.assertEqual(set(self.sources) - set(self.spans),
                         {"DUAL.DAT", "LSMD.DAT", "STAFF1.DAT", "STAFF2.DAT", "MEMORY.DAT",
                          "S_DUMMY0.SPC", "S_DUMMY1.SPC", "HYOUI_JG.SPC"})

    def test_unmasked_runs(self):
        # Scan original bytes before consulting the span map, including the
        # non-text DATs. See docs/re/extraction.md for the numeric/VM matches.
        pairs = rb"(?:[\x81-\x84\x87-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}"
        kana = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){2,}"
        names = "天童 憑太 生駒 勇花 天霧 千晶 高千穂 豊田 裕子 松岡 えみり 啓吾 アルニコ 宮崎 圭一郎 源一郎 沙也加 雄太 蒔田 史郎"
        named = b"|".join(re.escape(s.encode("cp932")) for s in names.split())
        misses = set()
        for name, raw in self.sources.items():
            mask = bytearray(len(raw))
            for a, b in self.spans.get(name, []):
                self.assertFalse(any(mask[a:b]), (name, a))
                mask[a:b] = b"\1" * (b-a)
            for pattern in (pairs, kana, named):
                end = 0x3FF0 if name == extract.EXE and pattern == pairs else len(raw)
                for m in re.compile(pattern).finditer(raw, 0, end):
                    if not all(mask[m.start():m.end()]):
                        misses.add((name, m.start()))
        self.assertEqual(misses, {
            ("S_URA___.SPC", 0x190A), ("T0018004.SPC", 0x9FD), ("TT018004.SPC", 0xDB4),
            (extract.EXE, 0xABA09), (extract.EXE, 0xABA1F),
            (extract.EXE, 0xAC019), (extract.EXE, 0xAC02F),
        })

    def test_after_halt_and_bad_pointer(self):
        raw = self.sources["E0004001.SPC"]
        self.assertEqual(sum(c.viewer_id is not None for c in spc.calls(raw)), 99)
        damaged = bytearray(raw)
        _, end = self.spans["E0004001.SPC"][0]
        damaged[end+3] ^= 1  # NUL, LEA, reg, low byte of target
        with self.assertRaisesRegex(ValueError, "bad LEA"):
            spc.calls(damaged)
