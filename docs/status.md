# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract: not started. Phase 3 (identity build) done 2026-12-25.
- **Done:** repo wired; both discs repack byte-identical, and `STR.D` with its EXE tables does too
  (`tests/test_identity.py`). `discdata.pack_str()` also takes files that grew; that is unit-tested, not booted. FEY blocks
  only round-trip after decompression (`docs/re/files.md`). No edits applied yet: when they are, copy the tree and leave
  `work/discN/tree` pristine, or the identity test fails. Recon notes: `docs/re/README.md`. Debug tool:
  `tools/debug/warp.lua` lands on any scene, choice, battle, battle movie, menu, save screen, ending or voice clip by name;
  `regen.py` reaches all 525 listed ones and boots the edited saves; `save.py` edits a memory card.
- **What the game is made of:** no dialogue text at all. The story is about 6.9 hours of voice (940 clips), so the job is
  subtitles drawn at runtime, plus redrawing the pictures listed in `docs/re/graphics.md`. The only real string is the
  memory-card save title.
- **Next:** phase 4. The clip viewer (`clip_1001`, `--var COUNT=94`) is this game's string viewer.
- **For phases 4 and 5:** transcribing 6.9 hours needs speech recognition plus a check by ear. Start that early: it is the
  longest job. The subtitle text needs a time source per clip and a font; free RAM is in `docs/re/files.md`.
- **Corrected in phase 2:** op 27 is 7 bytes, not 46. The old length hid six story clips (1084, 2117, 3112, 4147, 5098, 7154)
  that play after the best battle result; `tests/test_recon.py` now checks that every jump lands on an opcode. The 22 clips
  no scene plays are the title call and the 21 profile lines: they need subtitles too.
- **Tools:** `discdata.py` (index tables), `fey.py` (compression), `scenes.py` (scene code), `gfxdump.py` (render all graphics),
  `psxstate.py` (RAM and VRAM from a savestate), `debug/ramtrap.lua` (free-RAM proof).
- **Not verified:** keyboard input in the PCSX-Redux window (needs a person at the window). Default keys in
  `tools/emu-config/pcsx.json`: arrows, Enter = Start, X = cross, D = circle. Pad input passed `emu.py --selfcheck`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: spoken lines get subtitles and the Japanese voices stay.
