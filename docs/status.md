# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. Phase 1 (recon) done 2026-12-25.
- **Done:** repo wired; both discs unpack and build (no edits applied yet; the output matched both dumps' SHA-1 on 2026-12-25,
  so phase 3 only needs that comparison as `tests/test_identity.py`). Recon notes: `docs/re/README.md`.
- **What the game is made of:** no dialogue text at all. The story is about 6.9 hours of voice (940 clips), so the job is
  subtitles drawn at runtime, plus redrawing the pictures listed in `docs/re/graphics.md`. The only real string is the
  memory-card save title.
- **Next:** phase 2. The game has its own debug menu (`docs/re/scenes.md`, `tools/debug/debugmenu.lua`): build the scene warp on
  it, one row per scene id in `tools/debug/scenes.tsv`.
- **For phases 4 and 5:** transcribing 6.9 hours needs speech recognition plus a check by ear. Start that early: it is the
  longest job. The subtitle text needs a time source per clip and a font; free RAM is in `docs/re/files.md`.
- **Tools:** `discdata.py` (index tables), `fey.py` (compression), `scenes.py` (scene code), `gfxdump.py` (render all graphics),
  `psxstate.py` (RAM and VRAM from a savestate), `debug/ramtrap.lua` (free-RAM proof).
- **Not verified:** keyboard input in the PCSX-Redux window (needs a person at the window). Default keys in
  `tools/emu-config/pcsx.json`: arrows, Enter = Start, X = cross, D = circle. Pad input passed `emu.py --selfcheck`.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Default taken: spoken lines get subtitles and the Japanese voices stay.
