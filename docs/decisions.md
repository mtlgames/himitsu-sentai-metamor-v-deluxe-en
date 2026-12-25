# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-25 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer |
| D2 | 2026-12-25 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-25 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-25 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first |
| D5 | 2026-12-25 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original Japanese logo stays only if it has no official English version |
| D6 | 2026-12-25 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking |
| D7 | 2026-12-25 | Saves, cards or states the user has | - | None provided: build the debug tool as usual |
| D8 | 2026-12-25 | Review agent | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, run through the skill's `review_agent.py` |
| D9 | 2026-12-25 | Publishing | - | The run ends at a built and verified release zip: never `gh release create`, never change the repo's visibility |
| D10 | 2026-12-25 | Re-encoded opening movie in the patch | carry it (about 40 MB a disc, 20 MB packed); leave the movie Japanese | Default taken by the agent under D6, not yet confirmed by the owner: carry it. D3 and D5 ask for English credits, and subtitles cannot be drawn on the 24-bit movie. Needs `MAX_CARRY_MB` = 48 in `tools/release.py`, for MET.1 only: check that the audit names no other large file. 2026-12-25, phase 9: the audit measured 48.6 MB carried on disc 1 (MET.1 46.3 MB, redrawn `STR.D` 1.6 MB, the rest under 0.2 MB each), so the limit is 52 |
| D11 | 2026-12-25 | Exception to D4: the timetable on the wall in BG.D 20 | weekday initials (M T W T F S); leave the kanji | Taken by the agent under D6: initials. The columns are six pixels wide, and the Japanese has one letter a day, too |
| D12 | 2026-12-26 | Publishing v1.0 | - | The owner asked to publish, then clean up. Ends D9: repo public, GitHub release v1.0, then `tools/clean.py --yes` |
