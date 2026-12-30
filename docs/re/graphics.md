# Graphics text and FMV survey (Phase 1)

Complete static survey of all **1,192 `.TIM` textures** across all four image archives (`SYS.NFP`, `SDC.NFP`, `CHR.NFP`,
`BGT.NFP`) plus the opening movie `VOICE/OP.STR`. Every UI, menu, card, ending, effect, dictionary, background, and CG
image was decoded and visually inspected.

- `SDC.NFP` (27 TIMs): 0 Japanese text (SD chibi character sprites only).
- `CHR.NFP` (329 TIMs): 0 Japanese text (character standing sprites and sepia memory sprites only).

## In-scope graphics text to redraw in English (Phase 6 -> re-import Phase 7)

`done` = the English version is specified in `gfx/*.tsv` and drawn by `tools/gfx.py` (`--check` compares this list with
the redraws). The build does not import them yet: phase 7 calls `gfx.redrawn()` + `gfx.replace()`, and
`patches.sprites()` for the menu labels that moved on their sheet (`gfx/cells.txt`).
Illegible in the original, so the English is our own: the `EF026`/`DIC_0005` headline, the `EF025`/`DIC_0147` small
print and the `EF063` love letter. That letter and the `EF036` diary are on screen before the script picks a branch, so
their English fits every branch and names nobody; the branch's own rows say the rest.

Per decision **D3** (English credits) and **D5** (translate all UI/titles/menus/banners/cards; keep JP title logo only
where no official English logo exists):

### 1. `SYS.NFP` `.PAK` UI & credits atlases (17 TIMs across 9 PAKs)

| Archive / File | Entry | Size / bpp | Japanese text / contents | Status |
|---|---|---|---|---|
| `SYS.NFP` / `TITLE.PAK` | `A00_01_S.TIM` | 64×24 4bpp | Title button: `はじめから` (New Game) | done |
| `SYS.NFP` / `TITLE.PAK` | `A00_02_S.TIM` | 64×24 4bpp | Title button: `つづきから` (Continue) | done |
| `SYS.NFP` / `TITLE.PAK` | `A00_03_S.TIM` | 64×24 4bpp | Title button: `おもいで` (Memories) | done |
| `SYS.NFP` / `TITLE.PAK` | `A00_04_S.TIM` | 64×24 4bpp | Title button: `せってい` (Settings) | done |
| `SYS.NFP` / `TITLE.PAK` | `A00_05_S.TIM` | 64×24 4bpp | Title button: `おんがく` (Music) | done |
| `SYS.NFP` / `TITLE.PAK` | `A00_10_S.TIM` | 256×32 4bpp | Title prompt (2 states): `すたーとぼたんをおしてね♥` | done |
| `SYS.NFP` / `A01.PAK` | `A01_00_S.TIM` | 256×256 4bpp | Date/time HUD (`月`, `日`, `あさ`, `ひるやすみ`, `ほうかご`, `ゆうがた`, `よる`, `しゅうぎょう`; keep small JP logo in upper-right per D5) | done |
| `SYS.NFP` / `A02.PAK` | `A02_00_S.TIM` | 256×256 4bpp | Calendar UI (`終了` button) | done |
| `SYS.NFP` / `A02.PAK` | `A02_10_S.TIM` | 256×256 4bpp | Organizer/Scheduler UI (`朝`, `昼休み`, `放課後`, `夕方`, `その他`, `お昼`, `イベント`, `戻る`, `辞書`, `日記`, `日程表示スケジューラー`) | done |
| `SYS.NFP` / `A03.PAK` | `A03_00_S.TIM` | 256×256 4bpp | Save/Load/Card UI (`月`, `日`, `あや`, `ゆうか`, `ちあき`, `ゆうこ`, `えみり`, `その他`, `朝`, `お昼`, `昼休み`, `放課後`, `夕方`, `夜`, `戻る`, `シナリオ達成率`, `データが壊れています`, `ファイルが壊れています`, `メモリーカードがありません`, `メモリーカード1/2`, `プレイ時間`, `時間`, `分`, `回目`, `回`, `思い出`, `エンディング`, `続き回目`, `プレイデータ`) | done |
| `SYS.NFP` / `A05.PAK` | `A05_00_S.TIM` | 256×256 4bpp | Profile names & labels (`生駒 勇花`, `天霧 源一郎`, `高千穂 彩`, `鳳 啓吾`, `天霧 千晶`, `雄太`, `アルニコ`, `天霧 沙也加`, `松岡 えみり`, `豊田 裕子`, `宮崎 圭一郎`, `出会い`, `性格`, `趣味`, `特技`, `好きな場所`, `秘密`, `アルバム`) | done |
| `SYS.NFP` / `DEBFONT.PAK` | `COM_SP01.TIM` | 104×112 4bpp | Shared button legend (`選択`, `決定`, `キャンセル`, `取消`, `戻る`) | done |
| `SYS.NFP` / `DEBFONT.PAK` | `A06_04S.TIM` | 64×96 4bpp | My Room menu (unselected): `SAVE`, `LOAD`, `電子手帳`, `設定`, `寝る`, `出かける` | done |
| `SYS.NFP` / `DEBFONT.PAK` | `A06_05S.TIM` | 72×96 4bpp | My Room menu (selected): `SAVE`, `LOAD`, `電子手帳`, `設定`, `寝る`, `出かける` | done |
| `SYS.NFP` / `DEBFONT.PAK` | `A06_06S.TIM` | 64×16 4bpp | Dictionary button (unselected): `辞書` | done |
| `SYS.NFP` / `DEBFONT.PAK` | `A06_07S.TIM` | 72×16 4bpp | Dictionary button (selected): `辞書` | done |
| `SYS.NFP` / `MOVEMAP.PAK` | `PRE_00A.TIM` | 160×160 4bpp | Move-map location list (~20 location names: `自宅`, `住宅街`, `商店街`, `病院`, `駅`, `勇花の家`, `千晶の家`, `彩の家`, `公園`, `文化センター`, `教室`, `図書室`, `保健室`, `屋上`, `体育館`, `部室`, `校庭`, `プール`, etc.) | done |
| `SYS.NFP` / `SOUND.PAK` | `A07_08.TIM` | 112×16 4bpp | Sound Mode header: `さうんど もーど` | done |
| `SYS.NFP` / `STAFF.PAK` | `STAFF_01.TIM`..`STAFF_05.TIM` | 5 × 256×256 4bpp | Complete end credits roll (cast, roles, staff names, music, special thanks; laid out by `STAFF2.DAT`) | done |

*(Also check `DEBFONT.PAK/H8_FONT.TIM` (128×96, 8×8 kana) in Phase 2/5 to confirm whether anything in-game draws from it.)*

### 2. `SYS.NFP` standalone TIMs (22 + 3 DIC copies)

| Archive / File | Size / bpp | Japanese text / contents | Status |
|---|---|---|---|
| `SYS.NFP` / `MVB00A.TIM`, `MVB00C.TIM`, `MVB00D.TIM`, `MVB00E.TIM`, `MVB00K.TIM`, `MVB00N.TIM`, `MVB00T.TIM`, `MVB00Y.TIM` | 8 × 80×60 8bpp | Move-map character/target portrait cards with JP nameplates (`あや`, `ちあき`, `アルニコ`, `えみり`, `けいご`, `御神刀`, `ゆうこ`, `ゆうか`) | done |
| `SYS.NFP` / `MEMO_A1`, `A2`, `B1`, `C1`, `C2`, `D1`, `E1`, `F1`, `G1`, `K1`, `S1`, `T1`, `Y1`, `Y2.TIM` | 14 × 320×240 8bpp | Memories gallery pages, each with bottom JP character nameplate (`高千穂 彩`, `雄太`, `天霧 千晶`, `アルニコ`, `松岡 えみり`, `宮崎 圭一郎`, `天霧 源一郎`, `鳳 啓吾`, `天霧 沙也加`, `豊田 裕子`, `生駒 勇花`) | done |
| `SYS.NFP` / `DIC_0005.TIM`, `DIC_0147.TIM`, `DIC_0149.TIM` | 3 × 160×120 8bpp | Dictionary thumbnails of `EF026` (newspaper), `EF025` (travel brochure), and `EF002`/`EF003` (fortune slips) — mirror the English `EF*` redraws | done |

### 3. `BGT.NFP` screens, ending cards, and plot props (59 TIMs)

| Archive / File | Size / bpp | Japanese text / contents | Status |
|---|---|---|---|
| `BGT.NFP` / `T_PAR02.TIM` | 320×240 | Start-of-game menu: `-- SELECT --` / `ゲームの遊びかた` / `オープニングを見る` / `オープニングをとばす` | done |
| `BGT.NFP` / `WARNING.TIM` | 320×240 | Opening fiction disclaimer card (`このお話は、フィクションだったりするので...`, referenced by `SCR`) | done |
| `BGT.NFP` / `OP0000.TIM` | 320×240 | Alternate formal fiction disclaimer card (`この物語はフィクションであり...`; redraw too in case loaded) | done |
| `BGT.NFP` / `LOAD001.TIM`..`LOAD005.TIM` | 5 × 320×240 | "Now Loading" screens with heroine names (`天霧 千晶`, `生駒 勇花`, `高千穂 彩`, `松岡 えみり`, `豊田 裕子`) | done |
| `BGT.NFP` / `END001.TIM`..`END037.TIM` | 37 × 320×240 | **All 37 ending epilogue cards** with Japanese story captions baked over the artwork (displayed via `STAFF1.DAT`) | done |
| `BGT.NFP` / `EF001.TIM`, `EF002.TIM`, `EF003.TIM` | 3 × 320×240 | Fortune slip cards: `大吉` / `中吉` / `大凶` | done |
| `BGT.NFP` / `EF025.TIM` | 320×240 | Travel brochure (`さわやか水上バスで おすすめコース`) | done |
| `BGT.NFP` / `EF026.TIM` | 320×240 | Local newspaper clipping (`ローカル新聞` / `天霧流落とし`) | done |
| `BGT.NFP` / `EF032.TIM` | 320×240 | Handwritten note card signed `裕子より` | done |
| `BGT.NFP` / `EF034.TIM` | 320×240 | Magazine ad (`EXTRA RARE`, `超レアアイテム10`, `絶対正義 響史郎`) | done |
| `BGT.NFP` / `EF036.TIM` | 320×240 | Diary/notebook spread with Japanese text | done |
| `BGT.NFP` / `EF062.TIM`, `EF063.TIM` | 2 × 320×240 | Two handwritten Japanese plot letters | done |
| `BGT.NFP` / `Y_05.TIM` | 320×240 | Event CG with giant red banner: `絶対、エミリをゲットせよ!!` | done |
| `BGT.NFP` / `T_20.TIM` | 320×240 | Doujinshi final page: `おしまい` ("The End") | done |
| `BGT.NFP` / `HAMIDASI.TIM`, `KAZUSA.TIM` | 2 × 320×240 | Secret/omake comic inserts referenced in `SCR` (`物語は続くと言うのか…`, `我が野望、突き進むのみ！ 上総介信長`) | done |
| `BGT.NFP` / `AHHHHH.TIM` | 320×240 | Omake sketch (`あ～っ！何でこの俺様を…`) referenced in `SYS` | done |

### 4. Signs, props and dictionary pictures (65 TIMs)

Added after the phase-6 review: lettering inside the scenery, first left out as "minor signage". D5 keeps only the logo.
`gfx/signs.tsv`; pictures that show the same art take the English over from one another (`view`, `gfx/sources.tsv`).

| Archive / File | Size / bpp | Japanese text / contents | Status |
|---|---|---|---|
| `BGT.NFP` / `BG0503.TIM` | 320×240 | Hospital counters `受付`, `会計`, `お薬窓口`; health notice | done |
| `BGT.NFP` / `BG0800.TIM`, `BG0801.TIM` | 2 × 320×240 | Hospital front `城島総合病院` (day, evening) | done |
| `BGT.NFP` / `BG1200.TIM`, `BG1201.TIM`, `BG1202.TIM` | 3 × 320×240 | Bathhouse curtain `ゆ` (day, evening, night) | done |
| `BGT.NFP` / `BG1403.TIM`, `Y_06.TIM` | 2 × 320×240 | Bathhouse door `女` | done |
| `BGT.NFP` / `BG1903A.TIM`, `BG1903B.TIM` | 2 × 320×240 | Shrine name slips `八百久`, `紅蓮` and cut-off ones | done |
| `BGT.NFP` / `BG2600.TIM`, `BG2601.TIM`, `BG2602.TIM` | 3 × 320×240 | Shop signs `サンテ`, `麻雀` and unreadable neighbours | done |
| `BGT.NFP` / `BG3203.TIM` | 320×240 | Bookshop `新書・文庫`, `新刊 文庫本フェア` | done |
| `BGT.NFP` / `BG4003.TIM` | 320×240 | Hobby shop `レーア`, its posters and window cards | done |
| `BGT.NFP` / `BG6700.TIM`, `BG6701.TIM` | 2 × 320×240 | Sweet shop `元祖` | done |
| `BGT.NFP` / `BG7103.TIM` | 320×240 | Gravestones `先祖代々之墓` | done |
| `BGT.NFP` / `BG7300.TIM` | 320×240 | Haunted house `屋敷` | done |
| `BGT.NFP` / `BG7503.TIM` | 320×240 | `更衣室` | done |
| `BGT.NFP` / `BG7800A.TIM` | 320×240 | Train `指定席` | done |
| `BGT.NFP` / `BG8501.TIM`, `E_07.TIM` | 2 × 320×240 | Airport board `南ウイング到着` | done |
| `BGT.NFP` / `BGA803.TIM`, `T_19.TIM`, `T_19B.TIM`, `T_19C.TIM` | 4 × 320×240 | Comi-T hall: banners, card, book covers | done |
| `BGT.NFP` / `BGD003.TIM`, `Y_19.TIM` | 2 × 320×240 | Arena banners `闘魂`, `ガンバレ！` | done |
| `BGT.NFP` / `BGD600.TIM` | 320×240 | `たばこ` | done |
| `BGT.NFP` / `T_02A.TIM`, `T_02B.TIM`, `A_05A.TIM`, `A_05B.TIM` | 4 × 320×240 | Street signs `中西屋`, `ミラ` | done |
| `BGT.NFP` / `E_06.TIM` | 320×240 | Child's sign `あまぐり たべたい` | done |
| `BGT.NFP` / `E_09A.TIM`, `E_09B.TIM` | 2 × 320×240 | Cinema lamps `非常口`, `出口` | done |
| `BGT.NFP` / `C_24.TIM`, `NAME_G.TIM` | 2 × 320×240 | Photo book `早瀬由美 写真集 ～夏の想い～` | done |
| `BGT.NFP` / `T_04.TIM` | 320×240 | Magazine: the page `EF034` lying on the desk, both sides of the spread | done |
| `BGT.NFP` / `T_17A.TIM`, `T_17B.TIM` | 2 × 320×240 | Infirmary log `保健室日誌`; comic sound effects `ドカ`, `ビカッ` | done |
| `BGT.NFP` / `EF030.TIM` | 320×240 | English notebook: Japanese glosses | done |
| `BGT.NFP` / `EF060A.TIM`, `EF060B.TIM` | 2 × 320×240 | Phone keys `転送`, `ファックス`, `メモリー`, `留守`, `保留` | done |
| `BGT.NFP` / `EF061.TIM` | 320×240 | Charm `天霧神社` | done |
| `SYS.NFP` / `DIC_0105.TIM`, `DIC_0116.TIM`, `DIC_0118.TIM`, `DIC_0133.TIM`, `DIC_0134.TIM`, `DIC_0136.TIM`, `DIC_0143.TIM`, `DIC_0165.TIM` | 8 × 240×160 8bpp | Dictionary cuts of the pictures above | done |
| `SYS.NFP` / `DIC_0036.TIM`, `DIC_0037.TIM` | 2 × 240×160 8bpp | Charts of the ten stems and twelve branches | done |
| `SYS.NFP` / `DIC_0049.TIM`, `DIC_0050.TIM`, `DIC_0053.TIM`, `DIC_0063.TIM`, `DIC_0064.TIM`, `DIC_0065.TIM`, `DIC_0070.TIM`, `DIC_0071.TIM` | 8 × 240×160 8bpp | `小さな巨人 ミクロマン` logos, `スパイマジシャンシリーズ`, `ミクロマンコマンド` | done |
| `SYS.NFP` / `DIC_0168.TIM` | 240×160 8bpp | Wrapper `鳥越神社 大祓形代` | done |

### 5. Lettering checked place by place (x,y,w,h)

An image can change and still keep Japanese somewhere else in it. `tools/gfx.py --check` looks at each place below on its
own: at least a quarter of its pixels must differ from the original. Every copy of the EF034 magazine page is here.

| Archive / File | Place | Japanese text / contents | Status |
|---|---|---|---|
| `BGT.NFP` / `EF034.TIM` | 50,122,43,21 | Car bonnet `雷神` (RAIJIN) | done |
| `BGT.NFP` / `EF034.TIM` | 198,166,102,24 | `絶対正義` (Absolute Justice) | done |
| `BGT.NFP` / `EF034.TIM` | 205,194,112,36 | `響史郎` (Shiro Hibiki) | done |
| `BGT.NFP` / `T_04.TIM` | 227,126,33,29 | The same page on the desk: `正義 響史郎` (Justice / Shiro Hibiki) | done |
| `BGT.NFP` / `T_04.TIM` | 264,111,30,30 | `最後の大放出！`, `激レアアイテム１０` (Final Sale! / 10 Items) | done |
| `BGT.NFP` / `T_04.TIM` | 178,96,30,32 | The car page's caption lines | done |
| `BGT.NFP` / `END013.TIM` | 227,134,33,27 | Ending card, the same magazine 8 px lower: `正義 響史郎` | done |
| `BGT.NFP` / `END013.TIM` | 264,119,30,30 | `最後の大放出！`, `激レアアイテム１０` | done |

### 6. Movies

| File | Size | Japanese text / contents | Status |
|---|---|---|---|
| `VOICE/OP.STR` | 320×240, 15 fps | 11 caption lines: the lyrics of the opening song, part of the picture | done |

`done` = timed English in `gfx/movies.tsv`, checked and previewed on the real frames by `tools/movie.py`, and drawn over
the movie while it plays by `tools/lyrics.py` + `tools/lyrics.asm` (D19).

### Drawing facts found in phase 7

- **Title prompt** (`A00_10_S.TIM`): the game draws 13 cells of 16 px at an 11 px screen pitch, so the English is one letter
  per cell (`gfx/title.tsv`); cell 12 keeps the original heart. Two blink states, at y=0 and y=16.
- **Move-map place labels:** unselected places were drawn at half size (depth `0x400` set at `0x8006D9FC`), unreadable in
  English; `patches.MOVEMAP` draws all at `0x200` and drops the 8 px label nudge at `0x8006DB60`.

## Kept Japanese or unused (verified, out of redraw scope)

- **Official Japanese title logo (D5 — no official English logo exists; already contains English subtitle *"I've possessed your body!"*):**
  - 13 title-screen variants in `BGT.NFP`: `BG1600AZ`, `BG6200Z`, `BG6201Z`, `BG6202Z`, `BG6300AZ`, `BG6300BZ`,
    `BG6301AZ`, `BG6301BZ`, `BGD203Z`, `BGD303Z`, `BGD403Z`, `BGD500Z`, `BGE300AZ`.
  - `SYS.NFP/DIC_0000.TIM`, `SYS.NFP/SOUND.PAK/A07_01.TIM` (faint logo watermark), `BGT.NFP/TAITL3.TIM` (`Side story...` + small logo).
- **Illegible in the original (every image looked at, 2x to 6x zoom, plus an OCR pass):** marks that never form
  characters, so there is nothing to translate and nothing a player could read as Japanese text. Everything that forms a
  readable character is in section 4 instead.
  - `BGT.NFP`: menu boards `BGA300`, `A_03`; cinema posters `BG3400` to `BG3402`; posters `BGE400`, `BGE401`; magazines
    `BG1800`, `BG1801` and the three small lines under `EXTRA RARE` in `T_04` and `END013`; labels `BG4703`, `BG4800` to
    `BG4802`; signs about 5 px high `BG2903`; brush marks on the grave tablets of `BG7103`; the purple banner of `BGA803`; speech bubbles of `T_17B`.
  - `SYS.NFP`: `DIC_0028`, `DIC_0030`, `DIC_0045`, `DIC_0108`, `DIC_0112`, `DIC_0131`, `DIC_0144`.
- **A stamp:** the red seal in `BGT.NFP/KAZUSA.TIM`, Nobunaga's name in seal script beside the same name in English (D20).
- **Unreferenced/unused dev files (0 refs in EXE/SCR/SYS):** `BGT.NFP/TAITL2.TIM`, `OP_TEST.TIM`, `TIME0000.TIM`,
  `OMAKE.TIM`; dev placeholder cards `SYS.NFP/MVB210.TIM`, `MVB211.TIM` (referenced in table? verify in Phase 2).

## Opening FMV: `VOICE/OP.STR` (verified via `str2352.py` + `ffmpeg` + visual/audio inspection)

- **Format:** 49,738,112 bytes = 21,292 × 2336-byte Mode 2 sectors; MDEC video `320×240` at 15 fps (`2,127` frames =
  `141.8 s`); XA ADPCM audio `18900 Hz` stereo (`1,330` audio sectors).
- **Content:** Vocal Japanese opening theme song (*Melody* / 「メロディ」) with **Japanese lyrics hardcoded along the
  bottom** of the video frames (`君の微笑み思い出すたび`, `口ずさむメロディがせつなくて`, ... `時間をとめて`) and the
  title logo at the start. No spoken plot dialogue.
- **Patch-audit note (`platform-ps1.md` §FMV subtitles):** Re-encoding `OP.STR` carries ~49 MB of original footage in
  the xdelta patch (exceeds `patchaudit.py`'s 16 MB `MAX_CARRY_MB` limit). So the file stays as it is and the English is
  drawn at run time from the STR player (`0x800600B8`), decided in D19.
- **What the overlay does, as `tools/movie.py` previews it:** frames count from 0; from `first` to `last` of a row in
  `gfx/movies.tsv` it (1) rebuilds the band `0,201,320,28` in each column as a straight blend from the pixel in row 200 to
  the one in row 229, which removes the caption without a box, (2) draws the English line (white, 2 px dark outline) in
  `16,200,288,30`. The Japanese fades in and out over about 5 frames; `first` and `last` include its faintest frames.
- **The player:** decodes 320×240 in 24-bit and uploads twenty 16 px strips (24×240 VRAM halfwords, 48 bytes a row) from
  its slice callback (`LoadImage` call at `0x80060C78`). The disc's frame number is at `0x80114180` (from 1); it is latched
  when the frame goes into the decoder (`DecDCTin` call at `0x80060684`), since the disc reads ahead. The hooks edit each
  strip in RAM before its upload, so nothing is read back from VRAM. The code is in the player, so every caller gets it.
- **Where it lives:** a blob appended to the EXE, copied at startup to `0x8011E000` by a stub in the unused compressor
  (`exe.md`). Line bitmaps are 4 bpp with 16 (grey, picture weight) pairs.
- **Checked** in the emulator: the frame just outside and just inside every interval, dumped as uploaded.
