# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/fusion-pixel-12px-latin.bdf` | https://github.com/TakWolf/fusion-pixel-font, 12 px proportional, latin | OFL 1.1 | yes | subtitles (`tools/subfont.py`) | packed as 1-bit glyphs, outline added |
| `fonts/BarlowCondensed-SemiBold.ttf` | https://github.com/jpt/barlow | OFL 1.1 (`fonts/OFL-BarlowCondensed.txt`) | yes | plates, menus, credits, profiles (`TIGHT` in `tools/letter.py`) | drawn as pixels, some lines squeezed |
| `fonts/MPLUSRounded1c-Bold.ttf`, `fonts/MPLUSRounded1c-ExtraBold.ttf` | https://github.com/coz-m/MPLUS_FONTS | OFL 1.1 (`fonts/OFL-MPLUSRounded1c.txt`) | yes | story choices, title cards, headings (`ROUND`, `HEAVY`) | drawn as pixels, some lines squeezed |
