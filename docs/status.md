# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. Phase 0 (setup) done 2026-12-25.
- **Done:** repo wired, tools and BIOS fetched, both discs unpack and build. `tools/build.py` applies no edits yet; its output
  matched both dumps' SHA-1 on 2026-12-25, so phase 3 only needs that comparison as a test (`tests/test_identity.py`).
- **Next:** phase 1 recon on `work/disc1/tree` and `work/disc2/tree`. Files: `SLPS_016.26`/`.27` (EXE), `B.D`, `BG.D`, `STR.D`,
  `SND.DAT`, `BM.1`, `MET.1` (mixed Mode 2), `S00x.SXA` (mixed Mode 2: S001-003, 007, 008 on disc 1; S004-006, 008 on
  disc 2). Contents not examined.
- **Seen in the boot run:** opening movie with Japanese staff names burnt in, "メモリーカードチェック中" and "ロード中" screens,
  title menu buttons in Japanese (はじめから, ロード, メタモル図鑑, ???, サウンド, カーソル, 音楽集, ショック). Rows for the graphics survey.
- **Not verified:** keyboard input in the PCSX-Redux window (needs a person at the window). Default keys in
  `tools/emu-config/pcsx.json`: arrows, Enter = Start, X = cross, D = circle. Pad input passed `emu.py --selfcheck`.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
