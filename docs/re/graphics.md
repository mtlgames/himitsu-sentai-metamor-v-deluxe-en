# Graphics text survey

Method: `python -X utf8 tools/gfxdump.py work/survey/new` renders every slot and block. All distinct images were looked at,
plus frames of the three movies and the tours in `work/qa/`. The pictures, props and title cards also went through OCR,
which found nothing new. Text in the tables was read by eye from small images: **re-read it at full size when extracting**.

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
| Disc swap | 5001-5005 | DISCを入れ替えてね！, DISC 1に入れ替えて○ボタンを押して下さい, データロード中, これはDISC 1ではありません..., DISCが入っていません, ディスクホルダーが開いています |
| Episode title cards | BG.D 85, 88, 91, 94, 97, 100, 103 | see below |
| Episode end cards | BG.D 106, 109 | logo + またみてね |
| Next-episode preview | block in 116, 213, 315, 416, 515, 722 (264x50, 15-bit) | 次回予告 |
| Cast captions | 101 (six blocks, 256x128) | 新条咲慧, 佐山捺紀, 南百合麗子, 高杜くるみ, 友恵もえ子, 大紋寺長官, each with 声・ and the actor |
| Location plates | 35 blocks, 120x16 | see below |
| Story choices | 2000 (22 blocks, 160x32) | see below |
| Story choice screen parts | 2000 at 0xE100, 0x4193D | character names, a heading plate |
| Keyword buttons | 1001-1007 (four each) | not read yet: render with their palette |
| Battle commands | 1011-1017, B.D at 0x600 and the 0x8E00 + n x 0x20000 blocks | weapon and 必殺 / 超必殺 names, 使用出来ません, 信頼 |
| Profiles (メタモル図鑑) | 4010-4210, 21 cards, three strips each | a full page of facts per character: the largest block of text on the discs |
| Profile index | 3001 | heading メタモル図鑑 |
| Metamor Land | BG.D 118 | ベストエンディングおめでとう！ メタモルランド |
| Ending credits | 6999 (45 blocks), 6001 | roles and names, おわり; 6001 has the logo and キャスト |
| Opening movie | `MET.1` | staff and cast credits, five character name captions. English by ruling D3: re-encode the frames |

Title cards: 第一話 赤い成長！新条咲慧は最後のレッド / 第二話 青い閃光！メタモルブルー登場 / 第三話 紫の衝撃！パープルのピンチ /
第四話 黒い友情！謎の転校生 / 第五話 黄色い疑惑！もえ子の初恋 / 最終話 五色の勝利！メタモルVよ永遠に / 特別篇 銀色の遭遇！大紋寺長官の過去.

Location plates by scene: 102 通学路; 113, 608 校庭; 202, 695 保健室; 303, 690 南武遊園地; 304 芝居町; 308 咲慧の部屋; 309 TV局;
310 もえ子の家; 311, 501, 504, 691 伊上町; 409, 411 麗子の家; 413, 507, 512 裏通り; 511 グラムスのアジト; 607 地下工場;
609 アドニス邸; 610-613 食堂; 692, 693 教室; 694 体育館; 702 公園; 703, 707 港; 711, 718 山中; 712 漁村;
713, 721 シャロンの別荘; 717 コクピット.

Story choices, some completed by a name drawn before them: キーワードを覚えた。/ に校内を案内してもらう / と逃げる / と下校する / を連れてくる(?) /
麗子と遊園地をパトロール / 捺紀と繁華街をパトロール / 麗子ともえ子を呼びにいく(?) / 捺紀とくるみを探す / を連れていく / くるみ達と調査に行く(?) /
捺紀達と帰宅する / 麗子とグラムスのアジトに向かう / 捺紀とくるみの三人でもえ子を追う / とパーティーに行く / と一緒に行く / 麗子と聞き込みに出る /
捺紀とくるみをなだめる / 麗子、くるみと円盤を追う / 捺紀、もえ子と聞き込みに行く / 捺紀と麗子でシャロンの部屋へ行く / くるみともえ子の宿題を手伝う.
(?) = not sure of the reading.

## Text inside pictures

Ruling D5 says translate all graphics text, so these are in too, after the list above.

| Picture | Source | Text |
|---|---|---|
| School gate sign | BG.D 7 | かもめ第三小学校 |
| Newspaper | BG.D 50 | ニュース!!, 目撃者三十名以上!!, アマチュアUFO研究家 矢作さんのコメント, 「謎の光の正... |
| Film poster | 105 at 0x4A3C2 | 主演 高杜くるみ, チベットの少女 |
| Newspapers and T-shirt | 703 at 0x2ECAC, 0x35EBD, 0x4604A, 0x5004F | UFO, UFOあらわる, 町長の談話 |
| Business card | 707 at 0x34536 | UFOディレクター 矢作順二 |
| Arithmetic book | BG.D 139 | さんすう |
| Logo in the corner of 20 pictures | BG.D 112-172 | the title logo: same ruling as the title screen |

Already English or invented script, nothing to do: BG.D 18 (castle sign), 21 (STUDIO), 25 (LUCIA), 35 (alien letters),
704 (alien letter), colour names in 3001. `BM.1` shows no text in the frames sampled.

## Not covered

- The movies were sampled about once a second, so a caption shorter than that could be missed.
- 1001-1007 and 2004 were seen without their real palettes. 6001-6036 are the credit pictures: only 6001 shows readable
  text; 6036 shows part of the logo.
- Metamor Land, the disc swap, the credits and the ending were surveyed from the files, not by playing them. Check them
  against the marker build in phase 5.
