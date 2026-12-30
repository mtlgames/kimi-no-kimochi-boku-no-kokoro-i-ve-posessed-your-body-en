# Glossary - Kimi no Kimochi, Boku no Kokoro

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Titles of the in-game dictionary entries (the highlighted words in dialogue) are in `docs/dictionary_titles.tsv`.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (-san, -kun, -chan, -sensei, -sama). Name order: Western (given name first).
- Romanisation source: official English names where they exist (`EF028.TIM` gives `E.Matsuoka`), else Hepburn without
  macrons. Yuuka keeps its double u so that Yuuka, Yuko and Yuta stay apart. Readings marked "voiced" were checked
  against the game's own voice clips (`tools/voice.py`).
- Credits: English.
- Register / flavour: light 1990s anime/dating-sim slice-of-life tone; keep character voices distinct. Sound effects: `*Slam!*`.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...' (around a title or a stressed word; "..." when it quotes speech),
  ・・・ -> `...`, ！？ -> `!?`, ～ -> `~` only where the drawl is playful, ー dashes -> `--`.
- The icon characters ①-⑫ are drawn pictures (anger mark, sweat drop, heart), not numbers: keep each one, after the
  sentence it decorates. ☆ ★ ♪ ♂ ♀ may stay where they read naturally.
- American spelling. School terms: second-year (not sophomore), homeroom teacher, class rep.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天童 憑太 | Hyota Tendo | — | Default protagonist name, player-editable, so nobody says it aloud | Ryuta |
| 生駒勇花 / 生駒 勇花 | Yuuka Ikoma | — | Childhood friend, karate, bathhouse family; calls him "Darling" (voiced) | Yuka |
| 勇花 | Yuuka | — | female | Yuka |
| 生駒 | Ikoma | — | voiced | |
| 天霧千晶 / 天霧 千晶 | Chiaki Amagiri | — | Shrine maiden classmate, female (family name voiced as "Amagiri") | Amagi |
| 千晶 | Chiaki | — | female | |
| 天霧 | Amagiri | — | voiced | Amagi |
| 高千穂彩 / 高千穂 彩 | Aya Takachiho | — | Class rep, wealthy heiress, former band vocalist, female | |
| 高千穂 | Takachiho | — | voiced | |
| 委員長 | class rep / Class Rep / Rep | — | How the hero and others address Aya; "Class Rep" as a form of address | president |
| いんちょ / いんちょー | Reppy / Rep | — | Cheeky slurring of 委員長 (hero, Yuuka); drawled: "Re~ppy!" | Prez |
| 豊田裕子 / 豊田 裕子 | Yuko Toyoda | — | School nurse, assistant homeroom teacher, swim club adviser, female | Toyota |
| 裕子先生 | Yuko-sensei | — | | Yuuko |
| 裕子 | Yuko | — | female | Yuuko |
| 松岡えみり / 松岡 えみり | Emiri Matsuoka | — | Transfer student, female (`E.Matsuoka` on her card) | |
| えみり | Emiri | — | female | |
| エミリ | Emily | — | The real girl; the lab monitor spells it EMILY. えみり (Emiri) is the one at school | |
| 松岡 | Matsuoka | — | | |
| 鳳啓吾 / 鳳 啓吾 | Keigo Otori | — | Hero's best friend since kindergarten, male, a flirt (voiced) | Ohtori |
| 啓吾 | Keigo | — | male | |
| 鳳 | Otori | — | voiced | Ohtori |
| アルニコ | Alnico | — | Chiaki's dog, male | Aruniko |
| 宮崎圭一郎 / 宮崎 圭一郎 | Keiichiro Miyazaki | — | Aya's bodyguard, male | |
| 宮崎 | Miyazaki | — | | |
| 圭一郎 | Keiichiro | — | | |
| 天霧源一郎 / 天霧 源一郎 | Genichiro Amagiri | — | Chiaki's grandfather, lecherous shrine priest | |
| 源一郎 | Genichiro | — | | |
| 天霧沙也加 / 天霧 沙也加 | Sayaka Amagiri | — | Chiaki's older sister | |
| 沙也加 | Sayaka | — | voiced | |
| 前橋雄太 | Yuta Maebashi | — | | |
| 雄太 | Yuta | — | Grade-school boy genius, Microman fan | |
| 蒔田 | Makita | — | Homeroom teacher, male (voiced) | |
| 久我直人 | Naoto Kuga | — | Aya's late bandmate, male | |
| 直人 | Naoto | — | male (voiced) | |
| 葉月 | Hazuki | — | Ghost girl | |
| まさよ | Masayo | — | Aya's housekeeper, female | |
| 響史郎 / 響 史郎 | Shiro Hibiki / Absolute Justice | — | Tokusatsu hero (voiced); the show's title alone only in the two choices of T0003000 | |
| ダーリン | Darling | — | What Yuuka calls the hero | |
| 早瀬由美 | Yumi Hayase | — | Photo-book idol | |
| すけこ魔神 | Demon Lord Skirt-Chaser | — | Keigo's title | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天霧神社 | Amagiri Shrine | — | voiced | |
| 犬神神社 | Inugami Shrine | — | in Tokyo | |
| 城島病院 | Jojima Hospital | — | voiced | |
| 栄通り | Sakae Street | — | shopping street by the station | |
| 三星デパート | Mitsuboshi Department Store | — | the dictionary title alone says "Dept." to fit | |
| 雲龍 | Unryu | — | Yuuka's family bathhouse (voiced) | |
| 満月堂 | Mangetsudo | — | sweets shop (voiced) | |
| トレビ庵 | Trevi-an | — | cake shop | |
| 文化センター | Cultural Center | — | library, planetarium, internet | |
| ジャーディン・セクレ | Jardin Secret | — | hidden French restaurant | |
| シネマスフィア | Cinemasphere | — | | |
| フォーティワン・アイス | Forty-One Ice Cream | — | | |
| 社務所 | shrine office | — | | |
| 拝殿 | worship hall | — | | |
| レーア | Rare | — | Hobby Shop Rare (pun on レアもの) | Leia |
| Ｔ市 | T City | — | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 憑依 | possess / possession / possessed / possessing | — | The hero's power | |
| 御神刀 / ご神刀 | Sacred Blade | — | | |
| 大祭 | Grand Festival | — | shrine festival on the 19th; the 20-character schedule label alone may say "Festival" (`SHORT` in `tools/batches.py`) | |
| お神酒 | sacred sake | — | | |
| 式神 | shikigami | — | | |
| 依代 | yorishiro | — | the vessel an evil spirit is sealed in | |
| 強制解除 | forced release / force release | — | a possession that breaks against his will | |
| 意識レベル | consciousness level | — | | |
| 番台 | attendant's booth / booth | — | the raised seat in a bathhouse | |
| かかと落とし | axe kick | — | Yuuka's signature move | heel drop |
| 右突き | right punch | — | karate choices: menu and narration must agree | |
| 左突き | left punch | — | | |
| 下段蹴り | low kick | — | | |
| 二段蹴り | double kick | — | | |
| 上段蹴り | high kick | — | | |
| 必殺技 | killer move / secret weapon | — | | |
| 特訓 | special training / training | — | | |
| 押忍 | Osu | — | | |
| 大凶 | Great Curse | — | fortune slips | |
| 大吉 | Great Blessing | — | | |
| 中吉 | Middle Blessing | — | | |
| 調伏 | subjugation / subjugat | — | exorcising; the book is "All About Subjugation" | |
| 共犯者 | partner in crime / partners in crime | — | Emiri to the hero | |
| 絶対正義 | Absolute Justice | — | the TV show "Absolute Justice: Shiro Hibiki" | |
| 雷神号 | Raijin-go | — | Hibiki's car (red, open; seen in `EF034`; サイドシート = passenger seat), and the coin bank | |
| 忌垣 | imigaki | — | | |
| 人形代 | hitokatashiro | — | | |
| 癸 | Mizunoto | — | | |
| 天霧流 | Amagiri Style | — | | |
| インターハイ | Inter-High | — | | |
| 花火大会 | fireworks festival / Fireworks Festival | — | 15 September | |
| 忘れな草 | forget-me-not | — | | |
| ふぉーげっとみーのっと | Forget-Me-Not | — | the band Naoto and Aya were in, so written in quotes | |
| ジャリーズ事務所 | Jarry's Talent Agency | — | parody of Johnny's | |
| ミクロマン | Microman / Micromen | — | Takara's own English spelling; Micromen for several of them | |
| アクロイヤー | Acroyear | — | Takara's own English spelling | |
| ナイスバディ倶楽部 | Nice Body Club | — | late-night TV show | |
| 振り向いてＡＧＡＩＮ | Look Back AGAIN | — | film | |
| コミック＝トレジャー | Comic Treasure | — | doujin event | |
| ダイノバイザー | Dyno-Visor | — | | |
| 共犯者さん | Mr. Partner in Crime | — | Emiri to the hero (E0010008_0037, DIARY_0078) | |
| 本の森 | Forest of Books | — | bookstore | |
| ラフ・ダイアモンド | Rough Diamond | — | music magazine | |
| 理科室 | science room | — | | |
| 音楽練習室 | music practice room | — | | |
| 裕子先輩 | Yuko-senpai | — | Aya to Yuko | |
| 遠野 | Tono | — | a classmate | |
| 大逆転 | great reversal | — | the oracle, E0004001_0070; quoted again in E0015001_0058 | |
| 運命を信じる | believe in fate / believes in fate | — | Emiri's route, called back later | |
| 休息モード | rest mode | — | | |
| 実力テスト | achievement test / music test | — | the music one in A0043000 | |
| 奉納殿 | offering hall | — | shrine building | |
| 神殿 | sanctuary | — | shrine building | |
| 結界 | barrier | — | | |
| ご神木 | sacred tree | — | | |
| 屋形船 | pleasure boat / the boat | — | in full at first mention | |
| まんじゅう | manju | — | never "buns" | |
| 四尺玉 | four-foot shell | — | the giant firework | |
| 仕込み杖 | sword cane | — | | |
| 東京トレジャーアイランド | Tokyo Treasure Island | — | | |
| 君僕外伝 | KimiBoku: The Side Story | — | | |
| Ｔ市広報局 | T City Public Relations Office | — | | |
| 路地裏戦士 | Back-Alley Warriors | — | arcade game | |
| アスリート通信 | Athlete News | — | magazine; Ａ通 is "A-News" | |
| タウン・ランカー | Town Ranker | — | | |
| 裕子大明神 | Great Goddess Yuko | — | | |
| 思い出モード | Memories mode | — | | |
| 美奈ちゃん | Mina-chan | — | classmate | |

## Decisions from earlier batches
- 2026-12-30: 天霧 is "Amagiri" and 鳳 "Otori" in the voice clips. The earlier "Amagi" was a guess.
- 2026-12-30: 憑太 has no published reading. 憑 is read "hyo" (as in 憑依, the pun in the name), so Hyota, not Ryuta.
- 2026-12-30: エミリ is Emily and えみり Emiri: the difference is a plot point (E0012001_0063 "Really, it's spelled Emily.").
- 2026-12-30: the lyric 君の気持ち / 僕の心 (AA031000) echoes the game's title: "Your Feelings" / "My Heart".
- 2026-12-30: 3回忌 is the memorial two years after a death: "the second anniversary of his death".
- 2026-12-30: 臨兵闘者皆陣列在前 is "Rin! Pyo! To! Sha! Kai! Jin! Retsu! Zai! Zen!", broken where the Japanese breaks.
- 2026-12-30: the ghost proverb 正体見たり枯れ尾花: "the ghost turns out to be dry grass".
- 2026-12-30: the hero's drooled ～ちゅわん is "-chwan"; オフクロ is "Mom", and she calls by telepathy, not by phone.
- 2026-12-30: names in Yuko's manga: Hiroko, Hayato, Masato, Ayako, Chiharu, Yuika (結花).
