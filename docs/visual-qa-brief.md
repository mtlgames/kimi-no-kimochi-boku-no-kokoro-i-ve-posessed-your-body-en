# Visual-QA reviewer brief - Kimi no Kimochi, Boku no Kokoro (PS1)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- `glossary.md`, and for some sheets the original game's twin.

## Judge
The sheets:
- `walk/...`: full game frames at 2x, read left to right, top to bottom. Text is drawn straight over the picture, up to
  seven rows, with a small face icon left of spoken lines. The frames come from a walker that plays every line of a
  script in file order without taking branches, so **neighbouring frames can contradict each other, repeat a scene or
  show both answers of a choice. That is never an issue.** Judge each frame on its own.
- `pictures/...`: a redrawn sign, page, card or prop without text over it, beside the original where there is one.
- `menus/...`: menus, organizer, dictionary, diary, profile, save and load, name entry, sound mode, title, move map,
  staff roll. Magenta is empty sheet, not game. The frames are steps of one route, some forced:
  - `card_messages`: every message line of the memory card screens, two at a time, so **the two lines of a box need not
    belong together**. Judge spelling and fit only.
  - `diary`: a scrolling list; a page may start or end in the middle of an entry. `credits`: a rolling list that fades
    at the top and bottom edge and between pages.
  - `quiz`: the song titles are the soundtrack's own English titles; odd answers ("Alpha Centauri") are jokes.
  - `sound`: only a strip of the screen; titles flash in colour. `slots`, `name`: `WWWW WWWW` is a test name.

An `issue` is any of:
- Japanese still visible (see the standing non-bugs for what is allowed);
- text overflowing a box, clipped by a frame, or running off screen; text drawn over other text;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a last line holding one short word when it would fit above;
- an empty box where text belongs, or a box whose first row is blank while more text follows (a blank first row that
  sets one single line lower is the original's style);
- a cursor or icon covering a letter; two choices joined on one line; text left over from the previous entry;
  Japanese pixels left beside English;
- a redrawn picture whose English is unreadable, misspelt, out of perspective, or leaves pieces of the old lettering;
- a name that differs from `glossary.md`; a typo or a word missing from a sentence.

A defect that repeats across frames or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`. Name the frame (row and column), quote the text and say what is wrong.

Standing non-bugs, `ok`:
- the game's logo in Japanese, kept by the owner's ruling: 君の気持ち、僕のこころ in pink, blue and yellow-green bubble
  letters. It stands on the title screen, in the sound mode, as the picture behind many dictionary entries, and
  **behind the clock at the bottom right of nearly every frame, where the sheet often cuts it off so that only a pink
  ball and "の気持ち" show at the lower edge**. Never report it, whole or cut;
- text drawn over a picture, a logo or a printed page: the game has no box behind its text. Report it only when
  letters can't be read;
- the original's own English, kept: "UNDER LINE" in the settings, "Felix studio des.1998" in the credits, "TTI"
  (a dictionary word for Tokyo Treasure Island), the song titles ("KARATE TEAM PRACTISE"), "Forget-me-not" on the
  guitar pick and in the class rep's notebook, "E.Matuoka" on the school computer;
- `save`, `slots`: the slot in the middle covers part of the slots on both sides (a rotating wheel; "No Data",
  "Another Play"). `profiles`: the text window is see-through, so the dimmed menu shows behind it;
- one, two or three blank rows above a display line or a short passage: the original sets letters, signs, titles and
  thoughts lower in the box;
- a quotation opened in one box and closed in another; a picture (a fortune slip) that contradicts the text, because
  the walker shows the pictures of all branches;
- the lower part of the screen missing from a frame: the sheets cut it off;
- "boy-friend" in Chiaki's grandfather's lines (the original spells the word oddly on purpose); 'The Rockin' / Journal'
  on two rows, as in the original; a word alone on a last row; two "SELECT" menus or a menu behind dialogue in
  `Z0000000` (the walker plays every branch in a row); the same first-aid answer on three rows in `T0018004` and
  `TT018004` (the player's three answers, never picked here);
- a quotation mark that closes a phrase opened one or two rows higher (`something",`, `closer'!`): look for the opening
  mark in the rows above before calling it stray;
- `profiles`: an album page squeezed to a narrow strip (caught while it turns over); `dictionary`, `slots`: text over a
  drawing or its lettering, as in the original;
- the open magazine on the desk (`T_04`, `END013`): its headline and small print are as small as in the original beside
  it (`EF034` shows the same page at full size);
- `S_FUJITA`: the staff member's goodbye runs over "My ambition:" on the drawing, as the original's line does; the
  quotation in `to "have fun while you make / something",` opens on the row above (zoom in on it);
- a banner or page cut by the edge of the picture itself, where the original's lettering is cut at the same place;
- a missing letter or period: only when it is missing at 2x zoom too. White letters over white art are easy to misread
  at sheet size: look at a crop before reporting it;
- "JOJIMA GENERAL HOSPITAL" on the building: the sign gives the hospital's full name;
- the red seal beside "Nobunaga"; marks and lettering on posters, menus, shop signs and book spines too small to read
  (scenery; report it only if it is clearly Japanese);
- pictures caught in a fade, a flash or a red, sepia or grey tint; black or half-loaded backgrounds behind the text:
  the walker skips waits and loads pictures of both branches;
- a portrait standing over another, or a missing portrait, for the same reason;
- a small triangle or circle after the last word: the "press the button" mark;
- a page that ends without a full stop because the sentence goes on in the next box, and lines that end in "..." or "-";
- a word in another colour: a dictionary link. The colour may start or end one letter early or late (two letters
  share one glyph cell);
- English letters in fixed-width cells, so gaps in and between words are slightly uneven.
