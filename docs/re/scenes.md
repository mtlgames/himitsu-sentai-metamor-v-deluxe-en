# Scene bytecode, game modes, warps

`python -X utf8 tools/scenes.py` lists every scene, `tools/scenes.py ID` one scene. To see any of this on screen, use the
warp tool (last section).

- STR.D files 101-999 are scenes (127 distinct): bytecode from offset 0, graphics from 0x2000 on. **Verified**: all 127
  decode to the end with no unknown opcode (`tests/test_recon.py`).
- Loaded at `0x80150000`. Interpreter `0x800207C8`, dispatch through the jump table at `0x80010AAC`; its position is
  `0x80073E4C`. `0x80073DA8` = 1 lets it run the next op (a wait or a load clears it).
- Scene id = episode x 100 + n: 1xx-6xx are episodes one to six, 7xx the special episode. 690-695 are the endings (690 all
  friends, 691-694 one friend, 695 none; op 3B picks one from the trust values, 600 or more counts), 801 Metamor Land,
  802 the credits, 890-895 leftover sprite tests, 999 the screen after a won battle.

"Verified" below = read in the handler's code and seen on screen through a warp; "code" = read in the code only.

| Op | Args | Meaning | State |
|---|---|---|---|
| 00 | u8 picture | show a loaded background | verified |
| 01 | - | wait until the voice clip ends | verified |
| 02 | - | wait until the music fade ends | code |
| 03 | - | wait for circle | code |
| 05 | u16 big-endian | wait N frames (60 = 1 s) | verified |
| 07 | 3 bytes | fade | code |
| 08 | u16 trust, u8 which | pick a partner: names of up to four friends, by trust. **Has graphics text** | verified |
| 0A | u8 n | eyecatch: circle goes on, Start opens the pause menu, the only place to save | verified |
| 0B | 4 x u16 | load four backgrounds from BG.D | verified |
| 0C | u16 | jump forward from the next op | code |
| 14 | 8 bytes | mouth and face parts per character | guess: from its use around voices |
| 19 | 4 x u16 | jump by the answer to op 08 | code |
| 1D | u8 1-12 | a battle keyword is found | verified |
| 1F | 8 bytes | load music | code |
| 21 | u16 clip id | play a voice clip | verified |
| 25 | u8 | unlock a profile in メタモル図鑑 | code |
| 27 | 3 x u16 | jump by the battle result (1 best to 3), from the next op | verified: all targets are opcodes |
| 2D | u8 0 / 1 | load the choice pictures (2F) of the heroine as girl / transformed; without it the left panel stays black | verified |
| 2F | u8 1 / 0 | open / close the choice of whom to think of (left, up, right; portraits, timed by the next 05) | verified |
| 30 | 3 x u16 | jump by that choice | code |
| 31 | - | keyword screen before a battle | verified |
| 33 | u16 scene | next scene | verified |
| 34 | u8 way, u16 scene | leave story mode: 0 battle, 1 or 3 movie, 4 title; scene 401 asks for disc 2 | verified |
| 3B | - | ending by trust | code |
| 3C | 7 x u16 | next scene by episode | code |
| FF | - | go to the address in the save block | verified |

The rest have known lengths but no known meaning. No opcode carries text: there is no dialogue string to translate in
place (`text.md`).

## Game modes (verified)

Main loop `0x800130A4`, handlers at `0x80010300`: 0 debug menu, 1 battle, 2 story, 3 title, 4 movie. Each handler returns the
next mode. The debug menu is reachable in the shipped game: 音楽集 has a button code (Select + Start on tracks 1, 2, 3 in
turn; read in the code at `0x800174E0` case 100, not tried).

| Address | Holds |
|---|---|
| `0x801F7000` | current game state, same layout as a save slot (`save.md`) |
| `0x801F7100` | battle: +0..2 keyword attacks open, +3 stars, +8 result, +9 where to go after, +0xC movie |
| `0x801F7200` | endings seen (6), then profiles unlocked (20) |
| `0x801F6000` | memory-card block as last read |
| `0x80073D75` | title mode state: 8 logo, 10 menu, 13 submenu, 15 load?, 0x5D profiles, 0x5F one profile, 100 music |
| `0x80073EB1` | story mode: 1 eyecatch, 4 pause menu, 8 save list, 10 save?, 12 saved, 0x19 disc swap |
| `0x80073F5E` | battle: 1 choose a member, 3 choose the attack |
| `0x80079F90` | battle: numbers of the movies to play next, 0 ends the list |

Battles can't be lost: damage only goes down on the enemy's side and the result (1-3) depends on the turns used.
Battle movies are numbered 1-31 per episode; table of (sector, length) at B.D `(episode - 1) * 0x20000 + 0x8C80`, 8 bytes a
row. The same movie is shared between episodes.

## Warps (`tools/debug/`)

`warp.lua` redirects the mode table to a small routine that writes the game state and enters the mode, right after boot, so
every scene starts from a cold boot in about 3 seconds. Names and options are in its header.

- `regen.py` reaches everything in `scenes_d1.tsv` and `scenes_d2.tsv` (made by `regen.py --write`) plus the edited saves.
- Mid-scene points use the game's own "continue from a save" path, starting at the last background change before the point.
- **There is no text to page through, so the string viewer is a clip viewer**: `clip_1001` with `--var COUNT=94` plays every
  voice clip of that file in order in story mode. Subtitles added in phase 5 show there.
