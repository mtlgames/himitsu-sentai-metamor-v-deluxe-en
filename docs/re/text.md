# Text

## Verdict

The player sees **no string-based text** except the memory-card title. Everything else on screen is a picture
(`graphics.md`), and the story is voice only (`voice.md`). Checked by: a Shift-JIS scan of the EXE, a full decode of all
127 scenes (no text opcode), and the tours in `work/qa/`.

## Strings in the EXE (Shift-JIS, zero-terminated; verified by the scan)

| Address | Text | Shown to the player |
|---|---|---|
| `0x80011ED4` | ひみつ戦隊　メタモルファイブ　セーブデータ | yes: save title in the BIOS memory-card screen |
| `0x80011EBC` | `BISLPS-01626 MTMFIVE` | save file name: **do not change**, or old saves are lost |
| `0x80010018-0x800102F0` | debug menus (戦闘デバッグ, ストーリーデバック, サウンドデバッグ, ムービーデバッグ) | no: debug mode only, leave as is |
| `0x80012440` | ０-９Ａ-Ｆ | no: number printing for the debug text |

- Control codes in the debug strings: `\n` new line, `~cRGB` text colour, `%d` numbers.
- Pointers: strings are reached by `lui`/`addiu` pairs in code, not by a pointer table (e.g. `0x80013FE8` loads
  `0x80010204`). To move one, patch the pair.
- The debug menu draws Shift-JIS through a print routine that reports `bad sjis code` (`0x8003E118`) and `bad hankaku
  code` (`0x8004266C`). It most likely takes glyphs from the BIOS kanji ROM (guess: not traced). It could be the base for
  subtitles, but it is fixed-width; phase 5 decides.
