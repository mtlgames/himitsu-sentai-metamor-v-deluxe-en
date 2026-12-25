# Subtitle engine

`asm/subs.asm` (the code), `tools/subs.py` (script to pages to lists), `tools/subfont.py` (font), `tools/build.py` (puts them on
the discs). Tests: `tests/test_subs.py`. **Verified** = seen running in the emulator.

## How it works

- The game has no text, so subtitles are drawn on top of each finished frame, right after its own `DrawOTag` (`0x8003F8EC`).
- **Hooks** (six, the only changed code): end of frame in title mode `0x80016190` and story mode `0x80030DFC`; film frame upload in
  battle mode `0x800363B4`; start of a voice clip `0x80038428` and of a battle film `0x80038940`; file loader `0x8002335C`.
- **Time** comes from what the game already keeps (gp = `0x80073BE8`), so nothing can drift:
  - voice: sector under the head (`gp+0x488`, read back with GetlocP) minus the clip's first sector (`gp+0x458`), 150 a second. Shown
    only in state 1 (`gp+0x468`; 2 = seeking). **Verified**: 636 sectors in 254 screen frames, exactly real time.
  - film: frame number of the movie sectors (`gp+0x4C8`), 15 a second, from 1; 0 while seeking.
- **Which text**: clip id, or film id + `0x4000` (+ `0x8000` on disc 2, where seven ids are other films), is looked up in the scene's list,
  then in the resident one.
  - A scene's lines sit at the end of its STR.D file; `SUBS`, offset and size are at `0x1FF0` in it, behind the bytecode. The loader hook
    copies them to `0x800BF000` (22.5 KB at most).
  - Menu clips and films are in the EXE, behind the code.
- **Drawing**: a page is rendered once into a 256x30 texture of 4 bits at VRAM `256,480` (64x31 words with its two palettes) and then costs
  five small packets a frame. That VRAM strip was empty in all 527 savestates of phase 2.

## RAM (`0x800B2280-0x800CA000` is free, `files.md`)

| Address | Use |
|---|---|
| `0x800B2300` | `SUBS`, variables, packets, code, font, resident list; the EXE file grows over its own zeroed variables to reach here |
| `0x800BE000` | texture buffer, 4 KB; the build stops if the resident list reaches it |
| `0x800BF000` | the scene's list, up to `0x800C4800` |
| `0x800C5000` | `warp.lua`'s routine and clip list (debug only) |

A scene file may end no later than `0x801F6000`, where the save block starts: `0xA6000` bytes. `subs.py` checks it.

## Limits (measured in the marker build; `docs/boxes.tsv`)

- **300 pixels a line, two lines a page**, 15 rows a line. About 50 letters. More text becomes more pages, which share the line's time by length.
- Bottom row 184 in story mode, the lower edge of the picture; the trust bar is below it. **Moves up 16 while a place name, keyword message or
  choice label is on** (`0x80073EF5`, all drawn at rows 168-183): seen in scene 202 over 保健室.
- Bottom row 206 on the title screen (between PRESS START BUTTON and the copyright lines, when `0x80073D75 < 9`), and 226 in films and menus.
- A line stays 0.2 s after the voice, at least 1 s and long enough for 15 letters a second, but never into the next line.
- Marks in the `en` column: `|` new page, `\n` new line (for two speakers: `- ...\n- ...`).

## Seeing a line

- `clip_1001` with `COUNT=94` plays a whole voice file (`tools/debug/warp.lua`). Add `--script tools/debug/subwatch.lua` for a log of every
  page and its time, `--var PICS=1` for a picture of each, and a warning if anything writes over the engine.
- `tools/build.py --marker` builds `build/metamorv_dN_marker`: every line and picture shows its own id. `tools/debug/regen.py --marker`
  tours it.

## Not covered

- The opening movie (`MET.1`) is 24-bit: the GPU cannot draw on it. Its captions and song lines have to be put into the frames.
- The console's own memory-card screen was opened (its title bar was seen), but it did not list the emulator's card, so the save title
  in it was not seen. `build.save_title()` keeps to the original's 21 full-width letters.
