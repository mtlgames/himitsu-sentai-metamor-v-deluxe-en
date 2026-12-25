# Playtest reports (release candidate 1.0) and their rulings

Four agent playtesters, all chapters. No blockers, freezes or leftover Japanese.

- [x] (fixed) Opening movie: a girl's name card was drawn past the cut, over the next girl's picture (`tools/movie.py` `GIRLS`).
- [x] (fixed) Episode title cards: the subtitle reading the title covered the card's English (`tools/subs.py` `TITLE_CARDS`).
- [x] (fixed) `4115_04`: "Erika." alone on a last page (`tools/subs.py` `pages()`).
- [x] (kept) `6046_07` "do you know something of Demon Justice?": Reiko's formal voice.
- [x] (kept) `film_2002_01` "No, Leader!": reads as a refusal, as the Japanese does.
- [x] (kept) `1500_05/06`: the next-episode preview quotes the title across two subtitles.
- [x] (kept) Battle damage number covers a subtitle for a moment: the game's own overlay.
- [x] (kept) `s690` cast names are pale on the pale background: outlined, readable.
- [x] (kept) `s801` Metamor Land title: faint erasure marks by Kurumi (cosmetic, see `docs/status.md`).
- [x] (not a bug) `s895` has no subtitles: a leftover sprite test (`docs/re/scenes.md`).
- [x] (not a bug) `s600` smudge in the opening: the movie name-card fault above.
