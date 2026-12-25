# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate: not started. Phase 5 (engine spike and marker build) done 2026-12-25.
- **What the game is made of:** no dialogue text at all. The story is about 6.9 hours of voice (940 clips), so the job is
  subtitles drawn at runtime, plus redrawing pictures. The only real string is the memory-card save title.
- **Done:**
  - Both discs repack byte-identical (`tests/test_identity.py`). `work/discN/tree` stays pristine; changed files go beside it.
  - Subtitle engine (`asm/subs.asm`, `tools/subs.py`, notes in `docs/re/subtitles.md`): draws over scenes, menus, Metamor Land and
    battle films, timed from the disc position, pages long lines by itself. Font: Fusion Pixel 12 px, proportional.
  - `tools/build.py` puts the `en` column of `script/voice/` and `script/exe.tsv` into both discs. Pictures are not
    drawn yet: `tools/gfx.py` can put any changed picture back (`replace()`), and phase 7 has to make the English ones.
  - Marker build (`tools/build.py --marker`): every line and picture shows its id. All 525 screens of the tour load
    (`tools/debug/regen.py --marker`, states in `work/states_marker/`).
  - Width gate: `docs/boxes.tsv` has the room of every kind of text, `python -X utf8 tools/boxtext.py` checks it.
- **The script (`en` columns still empty):**
  - `script/voice/S001-S008.tsv`: 7,904 spoken lines with times and speaker. `movies.tsv`: 252 more in the battle films and
    the opening. How it was made and its marks (`-`, `(?)`, `／`): `docs/re/voice.md`.
  - `script/graphics/*.tsv`: 821 texts inside pictures; ids and layouts in `docs/re/graphics.md`. `script/exe.tsv`: the save title.
- **Next:** phase 6. First fill `glossary.md` (it has the cast as heard; look for official English spellings, add places and terms),
  then batches. Limits for translators:
  - Subtitles: 300 pixels a line (about 50 letters), two lines a page, 15 letters a second to be readable. Longer text becomes more
    pages. `|` = new page, `\n` = new line.
  - Pictures: widths in `docs/boxes.tsv`. Save title: 21 letters.
- **For phase 7:**
  - The opening movie (62 texts) can't take subtitles: its frames have to be re-encoded.
  - Cast captions of scene 101: keep the English in the top 90 rows, subtitles cover the rest. 3001 mixes several row widths,
    not worked out. The preview heading is one picture in six scenes (`gfx.PREVIEWS`).
- **Tools:** `discdata.py` (index tables), `fey.py` (compression), `scenes.py` (scene code), `gfxdump.py` (render all graphics),
  `psxstate.py` (RAM and VRAM from a savestate), `save.py` (memory card), `subfont.py` (font), `voice.py` to `voiceprint.py` (how the
  voice script was made), `debug/warp.lua` and `regen.py` (land on any scene, clip, film, menu by name), `debug/subwatch.lua` (log
  subtitles and overwrites).
- **Not verified:** nobody has listened to the transcript. It rests on two speech recognisers and a text clean-up; about 50 lines
  carry `(?)`. Speakers come from mouth animation or voice prints (93% right on unseen lines), and in films from the picture.
  The save title was not seen in the console's own card screen. Nothing was run on a real console. Keyboard input in the
  PCSX-Redux window needs a person at the window: default keys in `tools/emu-config/pcsx.json` are arrows, Enter = Start,
  X = cross, D = circle. Pad input passed `emu.py --selfcheck`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: spoken lines get subtitles and the Japanese voices stay. A listener
  who knows Japanese could check the `(?)` lines (`grep "(?)" script/voice/*.tsv`; audio in `work/voice/ID.wav`).
