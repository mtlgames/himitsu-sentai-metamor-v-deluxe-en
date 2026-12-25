# Graphics text survey

Method: `python -X utf8 tools/gfxdump.py work/survey/new` renders every slot and block. All distinct images were looked at,
plus frames of the three movies and the tours in `work/qa/`. The pictures, props and title cards also went through OCR,
which found nothing new.

Formats (verified: they render correctly):

- 8bpp with a 256-colour palette: scene blocks (palette in the 512 bytes before the block), BG.D 1-84, 106 and 109
  (palettes in file 2000 from 0x3400, 512 bytes each; 106 and 109 use 0xDC00 and 0xDE00).
- 15-bit: BG.D 85-105 and 112-174, each picture 320x240 in three slots (128 + 128 + 64 pixels wide); STR.D 4xxx, 5xxx.
- The strip layouts below (label sizes, columns) are the ones the images render at. Where each part is drawn on screen
  has not been traced.

## Must be redrawn

| Screen | Source | Text |
|---|---|---|
| Title logo, `★デラックス★` | 3001 | ひみつ戦隊メタモルV. Stays Japanese by ruling D5 unless an official English logo turns up |
| Title menu buttons | 2002 | はじめから, ロード, メタモル図鑑, ???, サウンド, カーソル, 音楽集, ショック, キーワード, セーブ, メタモルランド |
| Options | 2002 | ステレオ, モノラル, 振動ON/OFF, 左右で選択 / ○ボタンで決定 |
| Music player | 2002, 3001 | 演奏中, 準備中, 停止中, ページ, button help; heading 音楽集 |
| Music titles | 3010-3013 | 48 track names |
| Save, load, memory card | 2003, 2005, 3001 | about 20 messages, 第一..六話, 特別篇, 未使用, はい, いいえ |
| Clear-data save (disc 2) | 8000 | about 15 messages |
| Boot memory-card check | 9999 | メモリーカードチェック中, ロード中 |
| Battle loading | EXE `0x4BB98` (RAM `0x8005B398`, FEY type 2, 1711 B -> 512B pal + 64x48 8bpp) | ロード中 + gold bar (found in Phase 8 QA) |
| Disc swap | 5001-5005 | DISCを入れ替えてね！, DISC 1に入れ替えて○ボタンを押して下さい, データロード中, これはDISC 1ではありません..., DISCが入っていません, ディスクホルダーが開いています |
| Episode title cards | BG.D 85, 88, 91, 94, 97, 100, 103 | see below |
| Episode end cards | BG.D 106, 109 | logo + またみてね |
| Next-episode preview | block in 116, 213, 315, 416, 515, 722 (264x50, 15-bit) | 次回予告 |
| Cast captions | 101 (six blocks, 256x128) | 新条咲慧, 佐山捺紀, 南百合麗子, 高杜くるみ, 友恵もえ子, 大紋寺長官, each with 声・ and the actor |
| Location plates | 35 blocks, 120x16 | see below |
| Story choices | 2000 (22 blocks, 160x32) | see below |
| Story choice screen parts & HUD | 2000 at 0xE100, 0xFFF0, 0x4193D | character names (choices & trust bar), a heading plate |
| Keyword buttons | 1001-1007 | the 12 keywords of an episode |
| Battle commands | 1011-1017, B.D at 0x600 and the 0x8E00 + n x 0x20000 blocks | weapon and 必殺 / 超必殺 names, 使用出来ません, 信頼 |
| Profiles (メタモル図鑑) | 4010-4210, 21 cards, three strips each | a full page of facts per character: the largest block of text on the discs |
| Profile index | 3001 | heading メタモル図鑑 |
| Metamor Land | BG.D 118 | ベストエンディングおめでとう！ メタモルランド |
| Ending credits | 6999 (45 blocks), 6001 | roles and names, おわり; 6001 has the logo and キャスト |
| Opening movie | `MET.1` | staff and cast credits, five character name captions. English by ruling D3: re-encode the frames |

**Full texts, one row per line: `script/graphics/*.tsv`** (read at full size in phase 4). A row id is the source and a line
number: `STR2000@3c0f3_01` = STR.D file 2000, FEY block at 0x3C0F3; `BG85` = BG.D slot 85; `BD@8e00` = B.D block at 0x8E00;
`MET` = the opening movie. `tests/test_extract.py` checks that every plate, choice and credit block has its row.

Layouts found while reading them:

- 2000 story choices: 160x32, really one 320x16 line in two halves (upper half = left). `と連れてくる` is the game's own typo for を.
- 1001-1007: the 12 keywords of episodes 1-7 (1007 = the special episode), 72 wide, 16 rows each. 1011-1017 and the last 84 rows
  (from byte 350 x 256) of each B.D 0x8E00 block: 176 wide, labels 24 rows apart. B.D 0x600, from byte 95 x 256: the same, ten
  weapon and 必殺 labels.
- 3010-3013: 224 wide, 12 titles of 16 rows each. 2000 at 0xE100: 256 wide. 2000 at 0x4193D: 144 wide. All widths are in
  `gfx.WIDTH`, **verified**: every one shows its marker in place in the marker build. 3001 mixes several widths: parts `@a` to `@i` in `gfx.py`.
- Room to put a picture back: a block must fit its old place. `gfx.replace()` uses the quick packer, then `fey.compress_tight()`,
  which packs the untouched B.D blocks 4-8% smaller than the game did.
- 8000: 4 bits per pixel, 256 wide, palette in the first 32 bytes. 2002 and 2003: 256 wide. 2005: 152 wide. 6999 blocks: each has its
  own width, 96 to 250.
- 5004 + 5005: 15-bit, 128 + 104 pixels side by side; a spare digit `2` at the bottom replaces the `1` in DISC 1.

## Text inside pictures

Ruling D5 says translate all graphics text, so these are in too, after the list above.

| Picture | Source | Text |
|---|---|---|
| School gate sign | BG.D 7 | かもめ第三小学校 |
| Street in Shibai-cho | BG.D 19 (scene 304) | banner ポイ捨て禁止; signs セ (cut off by the edge: read as センター), 北, ピアノ (partly behind a tree: read from its first three letters) |
| Timetable in Sakie's room | BG.D 20 (scenes 308, 515, 601) | 月火水木金土, columns six pixels wide |
| Newspaper | BG.D 50 | ニュース!!, 目撃者三十名以上!!, アマチュアUFO研究家 矢作さんのコメント, 「謎の光の正... |
| Film poster | 105 at 0x4A3C2 | 主演 高杜くるみ, チベットの少女 |
| Newspapers and T-shirt | 703 at 0x2ECAC, 0x35EBD, 0x4604A, 0x5004F | UFO, UFOあらわる, 町長の談話 |
| Business card | 707 at 0x34536 | UFOディレクター 矢作順二 |
| Arithmetic book | BG.D 139 | さんすう |
| Logo in the corner of 20 pictures | BG.D 112-172 | the title logo: same ruling as the title screen |

Already English or invented script, nothing to do: BG.D 18 (castle sign), 21 (STUDIO), 25 (LUCIA), 35 (alien letters),
704 (alien letter), colour names in 3001. `BM.1` shows no text in the frames sampled.

BG.D 68-82 are not 256 wide but 320x128, stored as a left and a right half of 160x128 one after the other (parts of the growing
scenes). Drawn that way they show no text but the letter G on a badge.

Kept as they are, because no letter of them can be read even at ten times their size (strokes run together, 3 to 7 pixels a
character), so there is nothing to translate:

- BG.D 19: the small black print on the banner (two lines at the left, one above the red words), the oval lantern sign, the
  menu boards and the pink sign in the wreaths.
- BG.D 49 (street, scenes 703 and 712): the white sign on the pole, the shop's white plate, the brown board, the orange banner.

Found in Phase 8 QA (open minor follow-up for Phase 9 polish):
- `s801` Metamor Land gallery still (one of `BG.D 121-136`): partial school-gate pillar plaque `かも` behind Moeko.
- `BG.D 139` (`Math` notebook): tiny unreadable squiggles below the cat and white tag at bottom-left (`さんすう` itself is redrawn as `Math`).

## Not covered

- The movies were sampled about once a second, so a caption shorter than that could be missed.
- 1001-1007 and 2004 were seen without their real palettes. 6001-6036 are the credit pictures: only 6001 shows readable
  text; 6036 shows part of the logo.
- Metamor Land, the disc swap, the first 12,000 frames of the credits and the clear-data save were checked in the marker build.
  The rest of the credits and the profile and music pages past the first were only surveyed from the files.
- The cast captions of scene 101 reach down into the subtitle rows: draw the English in the top 90 rows of their pictures.
