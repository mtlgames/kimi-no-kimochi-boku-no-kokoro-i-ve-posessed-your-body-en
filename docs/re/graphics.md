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
print and the `EF063` love letter (built from the lines the hero reads in KK007004).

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

## Kept Japanese or unused (verified, out of redraw scope)

- **Official Japanese title logo (D5 — no official English logo exists; already contains English subtitle *"I've possessed your body!"*):**
  - 13 title-screen variants in `BGT.NFP`: `BG1600AZ`, `BG6200Z`, `BG6201Z`, `BG6202Z`, `BG6300AZ`, `BG6300BZ`,
    `BG6301AZ`, `BG6301BZ`, `BGD203Z`, `BGD303Z`, `BGD403Z`, `BGD500Z`, `BGE300AZ`.
  - `SYS.NFP/DIC_0000.TIM`, `SYS.NFP/SOUND.PAK/A07_01.TIM` (faint logo watermark), `BGT.NFP/TAITL3.TIM` (`Side story...` + small logo).
- **Educational kanji & Takara Microman toy brand photos in `DIC_*.TIM`:**
  - `DIC_0036.TIM` (Ten Heavenly Stems kanji chart), `DIC_0037.TIM` (Twelve Earthly Branches kanji chart) — literally
    illustrate the kanji explained by their dictionary entries.
  - `DIC_0049`, `0050`, `0053`, `0063`, `0064`, `0065`, `0070`, `0071` — official Takara *Microman* toy product
    photography/logos.
  - `DIC_0168.TIM` — photo of Shinto paper talismans.
- **Minor background scenery signage:** bathhouse curtain (`ゆ`), infirmary door sign (`保健室`), distant shop/gym
  banners in `BG*`, tiny illegible manga speech bubbles in `T_17A`/`T_17B`.
- **Unreferenced/unused dev files (0 refs in EXE/SCR/SYS):** `BGT.NFP/TAITL2.TIM`, `OP_TEST.TIM`, `TIME0000.TIM`,
  `OMAKE.TIM`; dev placeholder cards `SYS.NFP/MVB210.TIM`, `MVB211.TIM` (referenced in table? verify in Phase 2).

## Opening FMV: `VOICE/OP.STR` (verified via `str2352.py` + `ffmpeg` + visual/audio inspection)

- **Format:** 49,738,112 bytes = 21,292 × 2336-byte Mode 2 sectors; MDEC video `320×240` at 15 fps (`2,127` frames =
  `141.8 s`); XA ADPCM audio `18900 Hz` stereo (`1,330` audio sectors).
- **Content:** Vocal Japanese opening theme song (*Melody* / 「メロディ」) with **Japanese lyrics hardcoded along the
  bottom** of the video frames (`君の微笑み思い出すたび`, `口ずさむメロディがせつなくて`, ... `時間をとめて`) and the
  title logo at the start. No spoken plot dialogue.
- **Patch-audit note (`platform-ps1.md` §FMV subtitles):** Re-encoding `OP.STR` carries ~49 MB of original footage in
  the xdelta patch (exceeds `patchaudit.py`'s 16 MB `MAX_CARRY_MB` limit). Because it is a vocal song (not spoken
  dialogue), either leave `OP.STR` untouched or overlay English lyric subtitles at runtime via the STR player
  (`0x800600B8`) — flag as a non-blocking question in `docs/status.md`.
