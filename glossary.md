# Glossary - Kimi no Kimochi, Boku no Kokoro

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san, -kun, -chan, -sensei). Name order: Western (given name first).
- Romanisation source: official English names where they exist (`EF028.TIM` gives `E.Matsuoka`), else Hepburn without macrons.
- Credits: English.
- Register / flavour: light 1990s anime/dating-sim slice-of-life tone; keep character voices distinct. Sound effects: `*Slam!*`.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?, ～ -> ~.
- Preserve all `@` control codes (`@F_xxx`, `@f_xxx`, `@V...`, `@P_x`, `@T_xxxx`, `@D_xxxx`...`@D_FFFF`) and wait markers (`▼`, `●`).

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天童 憑太 | Ryuta Tendo | — | Default protagonist name (てんどう りゅうた); editable in name entry (`S_000001.SPC`) | Hyota |
| 生駒 勇花 | Yuuka Ikoma | — | Childhood friend (いこま ゆうか; `STEST.DAT`: `YU-KA`); calls protagonist "Darling" (`ダーリン`) | Yuka |
| 天霧 千晶 | Chiaki Amagi | — | Shrine maiden classmate (あまぎ ちあき; `STEST.DAT`: `CHIAKI`) | Amagiri |
| 高千穂 彩 | Aya Takachiho | — | Class rep, wealthy heiress (たかちほ あや; `STEST.DAT`: `AYA`) | |
| 豊田 裕子 | Yuko Toyoda | — | School nurse / homeroom teacher (とよだ ゆうこ; `STEST.DAT`: `YU-KO`) | Toyota |
| 松岡 えみり | Emiri Matsuoka | — | Transfer student (まつおか えみり; `EF028.TIM`: `E.Matsuoka`, `STEST.DAT`: `EMIRI`) | Emily |
| 鳳 啓吾 | Keigo Otori | — | Protagonist's mischievous best friend (おおとり けいご) | Ohtori |
| アルニコ | Alnico | — | Chiaki's dog (アルニコ) | Aruniko |
| 宮崎 圭一郎 | Keiichiro Miyazaki | — | Aya's bodyguard (みやざき けいいちろう) | |
| 天霧 源一郎 | Genichiro Amagi | — | Chiaki's grandfather (あまぎ げんいちろう) | |
| 天霧 沙也加 | Sayaka Amagi | — | Chiaki's older sister (あまぎ さやか) | |
| 雄太 | Yuta | — | Young boy / Microman fan (ゆうた) | |
| 蒔田先生 | Makita-sensei | — | Teacher | |
| 響 史郎 | Shiro Hibiki | — | Fictional hero / Easter egg character | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 憑依 | possession | — | Protagonist's psychic power | |
| 御神刀 | Sacred Blade | — | Shinto sword (`MVB00N.TIM`) | |

## Decisions from earlier batches
- Phase 1 recon (2026-12-30): verified character names from `STAFF_01.TIM`, `A05_00_S.TIM`, `MVB00*.TIM`, `EF028.TIM` (`E.Matsuoka`), and `STEST.DAT`.
