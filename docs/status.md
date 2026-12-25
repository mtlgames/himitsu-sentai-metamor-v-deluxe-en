# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. Phase 6 (translate) done 2026-12-25.
- **What the game is made of:** no dialogue text at all. The story is about 6.9 hours of voice (940 clips), so the job is
  subtitles drawn at runtime, plus redrawing pictures. The only real string is the memory-card save title.
- **Done:**
  - Both discs repack byte-identical (`tests/test_identity.py`). `work/discN/tree` stays pristine; changed files go beside it.
  - Subtitle engine (`asm/subs.asm`, `tools/subs.py`, notes in `docs/re/subtitles.md`): draws over scenes, menus, Metamor Land and
    battle films, timed from the disc position, pages long lines by itself. Font: Fusion Pixel 12 px, proportional.
  - `tools/build.py` puts the `en` column of `script/voice/` and `script/exe.tsv` into both discs. It does
    not put in the English pictures or the movie yet (phase 7).
  - Marker build (`tools/build.py --marker`): every line and picture shows its id. All 525 screens of the tour load
    (`tools/debug/regen.py --marker`, states in `work/states_marker/`).
  - Width gate: `docs/boxes.tsv` has the room of every kind of text, `python -X utf8 tools/boxtext.py` checks it.
- **The script (all English, every chapter reviewed `ok`):**
  - `script/voice/S001-S008.tsv`: 7,904 spoken lines with times and speaker. `movies.tsv`: 252 more in the battle films and
    the opening. How the Japanese was made and its marks (`-`, `(?)`, `／`): `docs/re/voice.md`.
  - `script/graphics/*.tsv`: 834 texts inside pictures; ids and layouts in `docs/re/graphics.md`. `script/exe.tsv`: the save title.
  - Save slots say "Episode 1": `asm/subs.asm` changes the pieces of a slot, so the English picture of 2003 and this code belong
    together. The build has the code but not the picture yet: until phase 7 a used slot shows cut Japanese there.
  - Empty `en` on purpose: STR6999@297e5_04 (CUBE), STR2002_08 (???), STR3013_07 (5 vs 1): drawn as they are.
  - Review: line and story review were one pass (`docs/reviewer-brief.md`); verdicts in `work/qa/story/`, fixes in `docs/polish.md`.
    After a script edit: `batches.py lint`, `boxtext.py`, and a new verdict for the chapter.
- **English pictures:** `python -X utf8 tools/letter.py` draws all of them into `work/gfx/en/` (15 s). It prints six parts of 3001 as
  not drawn: five have no Japanese, `@h` is the title logo with ★デラックス★, which stays (D5).
- **English opening movie:** `python -X utf8 tools/movie.py` writes `work/movie/MET.1` (2 min, only after a change). Final frames looked at.
- **Next: phase 7.**
  - `tools/build.py` `edit("en")`: call `letter.main()`, `gfx.english()` (as the marker kind uses `gfx.marker()`) and
    `movie.build()`, with `MET.1` going into both discs. Then set the phase's `check` in `docs/status.json`.
  - `gfx.english()` stops at the first picture that packs larger than its block: the place plate STR102 does (583 bytes, place for
    525), the other plates were not tried. `letter.py` has to draw those plates simpler (fewer soft edge colours), or shorter.
  - Look at the pictures in the running game (`regen.py`): so far only 2003 (load and save lists), 4170, BG19 and BG20 were seen
    there, in a test build. The rest only as sheets. Same for the movie.
  - Cast captions of scene 101: English must stay in the top 90 rows, subtitles cover the rest.
  - The movie makes each disc's patch carry about 40 MB (20 MB packed), over the 16 MB default of `patchaudit.py`: see D10.
- **Tools:** `discdata.py` (index tables), `fey.py` (compression), `scenes.py` (scene code), `gfxdump.py` (render all graphics),
  `psxstate.py` (RAM and VRAM from a savestate), `save.py` (memory card), `subfont.py` (font), `letter.py` (English pictures), `movie.py` (opening), `voice.py` to `voiceprint.py` (how the
  voice script was made), `debug/warp.lua` and `regen.py` (land on any scene, clip, film, menu by name), `debug/subwatch.lua` (log
  subtitles and overwrites).
- **Not verified:** nobody has listened to the transcript. It rests on two speech recognisers and a text clean-up; about 50 lines
  carry `(?)`. Speakers come from mouth animation or voice prints (93% right on unseen lines), and in films from the picture.
  The save title was not seen in the console's own card screen. Nothing was run on a real console. Keyboard input in the
  PCSX-Redux window needs a person at the window: default keys in `tools/emu-config/pcsx.json` are arrows, Enter = Start,
  X = cross, D = circle. Pad input passed `emu.py --selfcheck`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken for the movie's size: D10 in `docs/decisions.md`. Default taken: spoken lines get subtitles and the Japanese voices stay. A listener
  who knows Japanese could check the `(?)` lines (`grep "(?)" script/voice/*.tsv`; audio in `work/voice/ID.wav`).
