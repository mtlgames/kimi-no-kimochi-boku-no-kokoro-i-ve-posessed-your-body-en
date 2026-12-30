# Engine spike and marker tour

`python -X utf8 tools/marker_gate.py` builds the marker disc, compares SCR.NFP against the packed
Mode 2 payloads, runs the smoke and scene tests, boots extra routes, opens the resulting card in the
BIOS, runs the string viewer and checks [21 measured layouts](../boxes.tsv) with boxes.py.
The shots live under `work/states/` and `work/qa/marker/`. Plain `python -X utf8 build.py` still
produces the Japanese identity image. Use `--marker` for just the spike build.

## How to read a marker

Convert the three characters inside brackets to a base-36 integer. This is the row index in
`build/marker.tsv` with the comment header at 0. The sound test uses parentheses. The table gives the
stable script ID, layout and visible English. Special fields use meaningful test values instead of
prose, including the keyboard labels, underlines, default names and the debug bit digits. A0002014_0000
also shows the 95 printable ASCII characters and double spaces. Compare `work/states/dlg_aya.png`.
The script data in the repo remains Japanese. Nothing in this build is a translation batch.

## Encoding and insertion

- `tools/latin.py` packs two original 5-pixel-wide designs into a 15-pixel bitmap. The MSB-first
  halves leave clearance for the game's outline. Assignments follow the two kanji index tables at
  EXE file offsets A5154 and 9EB3C. There are 6,351 usable slots with the original four name
  characters left alone. Spaces, waits, face commands and dictionary commands stay separate.
  A pair of spaces becomes 8140. Odd-length runs end in a blank half. When encoding real dialogue,
  join text before packing and account for padding at color changes. Keep word spaces there where
  possible. The game does no English word wrapping.
- The first 1,404 pairs are stable across builds for name entry. Each field stores four cells.
  The first two tabs include A-Z, a-z and digits. Two more select mixed-case and lowercase pairs.
  The last tabs offer numbers and punctuation. `KANJI.DAT` is rebuilt within its sector allocation.
  Both default assignments use Tendo and Ryuta in their original family/given fields. The initial
  save and dictionary layouts still show family first. Preserve the variables' meaning and handle
  Western presentation when finishing the UI. Only the two startup modules reference the name SVARs.
- The 44 Japanese comparisons in S_000003 use fullwidth single keys. The test spellings are in
  `tools/insert.py` (SECRET in comparison order, then the original two-digit numbers). Type them
  with individual keys. For instance, END and 03 are separate inputs. Check staff spellings against
  the English credits and play through the secrets before release. These are engine data, outside the
  dialogue batches.
- `tools/spc.py` rewrites 10h literals, LEAs, branches, switch cases, handlers and all three symbol
  tables. No-op rewrites compare byte-for-byte after sector padding. The build checks literals and
  call order again after relocation. The message loader at 8002D890 checks each argument below
  256 bytes and the running size below 640. The uploader has 126 slots. Keep the seven-row limit
  across a block and the original control order. The marker archive grew 117 sectors. The repack
  adjusts the split before Track 2 by the exact sector delta. Rebuild states after changing LBAs.
- The bubble and sound test use small 8px sprites. Use uppercase ASCII there. At 800469F8,
  lowercase a..z map to sprite indices 0..25. The last sound-test byte is reserved for NUL.
  The title in the PS1 save header must use normal Shift-JIS. The gate checks the 38 bytes on the
  card and boots the BIOS browser with a copy of that card.

## Applying the measurements

The English budget counts printable ASCII after padding each independently encoded run to a pair.
Reserve the first cell beside a face. For blocks that mix narration and portraits the marker uses
the smaller limit. `build/original.tsv` and the last column in boxes.tsv calibrate Japanese separately.
In the original, lines of 18 cells and a few portrait rows of 19 extend into the margin. The stress
shot `probe/v_edge_p1.png` shows why the English uses 17 cells. The sprite and BIOS fonts also
count Japanese and English differently. The two boxes.py runs check the same IDs and shots.

- Keep the 13-cell diary/dictionary and 18-cell profile breaks explicit in the English editor.
  Pad back to the original record length. Dictionary record zero substitutes the player's name
  in the first row. Profile text uses all seven rows. The scene named organizer_diary opens the
  **schedule** for a future date. Select a past date to see the diary (`past`, scroll to final.png).
- Check the quiz in T0018004 with the variables populated. The six answers also recur in
  ordinary dialogue. The counter digits are concatenated in the _MAP_SYS debug display.
  `probe/v_counter_p1.png` tests the eight-digit layout through the game's message renderer.
- `tools/debug/view_strings.py` reads the selected disc's own SCR.NFP. It takes the original or an English disc
  (long messages are matched to their source ID by `tools/align.py`), not the marker disc: `tools/marker_gate.py`
  drives `string_viewer.lua` itself. Viewer snapshots test rendering, not runtime expressions or unlock logic.
  Marker coverage proves representative layouts and literal replacement. It cannot prove that
  every branch executes, that translated prose reads well, or that graphics are in English.

## English insertion (phase 6 spike)
- `python -X utf8 build.py --english` writes the rows of `script/*.tsv` that have English (`tools/english.py`);
  `tools/tour.py` cold-boots scenes of that build. Verified on A0002014, Y0012008 and the dictionary.
- Dialogue (`tools/scenes.py`): each `message` call is emitted again with one argument per English row. The control
  flow is followed to know how many of the 7 rows are taken; where a block overflows, a wait mark, a `messclr` and a
  new `message` go in, with their entries in the FUNC relocation table. Without edits all 256 scripts come out
  byte-identical.
- Dictionary (`tools/patches.py`): records widened from 144 to 192 bytes and six rows drawn 19 pixels apart instead of
  five at 23, so an entry is a title and five lines of 26 characters. Both readers (organizer `0x80054B20`, move map
  `0x800626D4`) only count and index records.
- Diary: `0x80068010..0x80068260` adds up strlen of the day's entries, allocates that much, joins them and scrolls by
  length / 26. An entry can have any number of 26-character rows if DIARY.DAT's pointer table is written again.
