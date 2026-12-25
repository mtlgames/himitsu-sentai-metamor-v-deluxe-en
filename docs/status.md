# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build: not started. Phase 4 (extract) done 2026-12-25.
- **What the game is made of:** no dialogue text at all. The story is about 6.9 hours of voice (940 clips), so the job is
  subtitles drawn at runtime, plus redrawing pictures. The only real string is the memory-card save title.
- **Done:** repo wired; both discs repack byte-identical, and `STR.D` with its EXE tables does too
  (`tests/test_identity.py`). `discdata.pack_str()` also takes files that grew; that is unit-tested, not booted. FEY blocks
  only round-trip after decompression (`docs/re/files.md`). No edits applied yet: when they are, copy the tree and leave
  `work/discN/tree` pristine, or the identity test fails. Recon notes: `docs/re/README.md`.
- **The script (`en` columns still empty):**
  - `script/voice/S001-S008.tsv`: 7,904 spoken lines with times and speaker. `movies.tsv`: 252 more in the battle films and
    the opening. How it was made and its marks (`-`, `(?)`, `／`): `docs/re/voice.md`.
  - `script/graphics/*.tsv`: 821 texts inside pictures; ids and layouts in `docs/re/graphics.md`. `script/exe.tsv`: the save title.
- **Next:** phase 5. Draw one subtitle over a running scene, timed from the clip (plan in `docs/re/voice.md`, free RAM in
  `docs/re/files.md`), then the marker build. The clip viewer (`clip_1001`, `--var COUNT=94`) is this game's string viewer.
  Some rows last over 9 s or hold over 60 characters: subtitles must page.
- **For phase 6:** `glossary.md` has the cast as heard; look for official English spellings, and fill places and terms, before
  the first batch. Spellings used in the Japanese: `docs/transcript-brief.md`.
- **Corrected in phase 4:** seven battle-film ids hold a different film on each disc (`docs/re/voice.md`); 119 films, not 112.
- **Tools:** `discdata.py` (index tables), `fey.py` (compression), `scenes.py` (scene code), `gfxdump.py` (render all graphics),
  `psxstate.py` (RAM and VRAM from a savestate), `voice.py`, `transcribe.py`, `transcript.py`, `speakers.py`, `voiceprint.py`
  (voice script), `debug/warp.lua` and `regen.py` (land on any scene, choice, battle, film, menu, ending or clip by name),
  `save.py` (memory card), `debug/ramtrap.lua` (free-RAM proof).
- **Not verified:** nobody has listened to the transcript. It rests on two speech recognisers and a text clean-up; about 50 lines
  carry `(?)`. Speakers come from mouth animation or voice prints (93% right on unseen lines), and in films from the picture.
  Keyboard input in the PCSX-Redux window (needs a person at the window): default keys in `tools/emu-config/pcsx.json`
  are arrows, Enter = Start, X = cross, D = circle. Pad input passed `emu.py --selfcheck`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: spoken lines get subtitles and the Japanese voices stay. A listener
  who knows Japanese could check the `(?)` lines (`grep "(?)" script/voice/*.tsv`; audio in `work/voice/ID.wav`).
