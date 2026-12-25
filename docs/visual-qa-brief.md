# Visual-QA reviewer brief - Himitsu Sentai Metamor V Deluxe

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (outside the standing non-bugs below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble, a subtitle;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- smudged, painted-over, or mismatched-background patches around redrawn graphics text (e.g. episode title cards, signs, banners);
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- subtitles overlapping a place name, keyword message, choice label, HUD hearts/names, or cast caption;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp (e.g. the `Loading` bar);
- anything identical in the original's sheet;
- the title logo `ひみつ戦隊メタモルV` and `★デラックス★` stay Japanese by ruling D5 (including in the corner of gallery/ending pictures `BG.D 112-172` and the credits logo);
- unreadable distant street signs in `BG.D 19` (small black banner print, oval lantern, menu boards, pink wreath sign) and `BG.D 49` (3-7 px blurred strokes, kept per `docs/re/graphics.md`);
- `???` on the locked title menu button, `CUBE` in credits, `5 vs 1` in the music player (intentionally unchanged);
- weekday initials `M T W T F S` on Sakie's room timetable (`BG.D 20`, ruling D11);
- the opening movie `MET.1` subtitle/credit lines are burnt into frames (ruling D3/D10), not runtime subtitles;
- debug menu (`debug`) retains its original Japanese dev-only Shift-JIS strings (not reachable in normal play, per `docs/re/text.md`);
- `music_0..7`: music titles with a star `*` reflect the original's `★`;
- `s690..s695`, `s801`, `s802`, `film_*`, or story scenes caught between voiced lines where no subtitle is currently playing;
- leftover sprite test scenes (`s890..s895`) and blank/fade transition frames on battle films (`film_*`);
- `"I'll till you, gumi!"` (`film_1516_01`): Gumeen the mecha farmer literally says `耕すグミ！`;
- `movie_1.png` (`extras/sheet` tile 3): five heroines' silhouettes in the dark, not kanji;
- `2011_07` `"first time you transformed?"`: translates Japanese `変身` per glossary (`変身 = transform`);
- multi-page auto-paginated subtitle lines ending mid-sentence (the next page continues the sentence);
- `boot_check` initial black power-on frame before `Checking memory card` / `Loading`.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
