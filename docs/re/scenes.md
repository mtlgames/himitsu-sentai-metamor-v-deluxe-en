# Scene bytecode

`python -X utf8 tools/scenes.py` lists every scene, `tools/scenes.py ID` one scene.

- STR.D files 101-999 are scenes (127 distinct): bytecode from offset 0, graphics from 0x2000 on. **Verified**: all 127
  decode to the end with no unknown opcode (`tests/test_recon.py`).
- Interpreter `0x80021990`, dispatch through the jump table at `0x80010AAC`. Lengths come from running each handler in
  an emulator, then checked by the decode above.
- Main mode dispatch table: `0x80010300`, modes 0-4; mode 0 is the debug menu.

| Op | Args | Meaning | State |
|---|---|---|---|
| 05 | u16 big-endian | wait N frames (60 = 1 s) | verified: scene 101 waits 51 s, its clip lasts 52 s |
| 21 | u16 clip id | play a voice clip | verified: every id is in the clip table |
| 33 | u16 scene | next scene | verified: chains 101, 102, 103... |
| 34 | u8, u16 scene | next scene if a condition holds | guess: from the branch in its handler |
| 0C | u16 | jump inside the scene | guess |
| 14 | 8 bytes | draw or place a part (22,470 uses) | guess: from its count |
| FF | - | end | verified |

The rest have known lengths but no known meaning. Scene id = episode x 100 + n: 1xx-6xx are episodes one to six, 7xx
is the special episode. What 690-695, 801-802 and 890-895 are for is not established.

No opcode carries text. There is no dialogue string to translate in place (`text.md`).

## Debug menu (verified: seen in the emulator)

Pointing modes 1-4 of the table at `0x80010300` to mode 0's handler opens "＊デバックモード＊ VER1.2": story by macro
number (guess: the scene id), battle by episode, sound, title, movie; trust values can be set. Phase 2 can build the
warp on it. `tools/debug/debugmenu.lua` opens it:
`emu.py build/metamorv_d1_en.cue --out work/qa/dbgmenu --route-str "2600 -;6 start;2000 -;6 start;600 -;6 circle;900 -" --script tools/debug/debugmenu.lua --var ON=5000`.
