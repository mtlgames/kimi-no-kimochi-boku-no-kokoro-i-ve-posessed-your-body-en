# Skill gotchas

- `references/platform-ps1.md` — mkpsxiso 2.30 joins multi-BIN dumps. Split at Track 2 INDEX 00 to preserve the 150 pregap sectors in the audio file and keep the data track byte-identical.
- `references/pipeline.md` §Extract — a VM HALT can precede more valid bytecode. Stopping there missed 100 viewer blocks in two SCRP files. Walk to the CODE boundary and cross-check every LEA.
- `references/emulator-qa.md` — PCSX route steps including "-" override the warp's L.press. Pass follow-up taps to the frame callback and use --frames. Lua io.open needs an absolute path because the process starts in tools/pcsx.
- `references/pipeline.md` §Width gate — boxes.py treats headers as data unless prefixed with #. Calibrate JP separately when the original prints past the intended right margin or a smaller font counts kana as single cells.
- `references/platform-ps1.md` — the PS1 BIOS browser needs a boot with no disc and no fastboot. An empty image with fastboot produced black frames. Use the game-written card copy.
- platform-ps1.md: XA archive FAT start fields may count 32-sector interleave blocks, not sectors; a decoded clip that says the wrong line is the sign (start x32).
- translation.md: voice clips settle name readings no web page gives; faster-whisper `small` on CPU is enough. `medium`/`large` died silently on 4 GB of free RAM and a pipeline hid the exit code.
- translation.md: `batches.py lint` skipped rows that hold only dots and marks, so they stayed Japanese full-width; the copy here has `punct`, and lint counts every visible row.
