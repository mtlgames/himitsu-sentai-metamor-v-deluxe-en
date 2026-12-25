# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: done 2026-12-25 (v1.0 published 2026-12-26: https://github.com/mtlgames/himitsu-sentai-metamor-v-deluxe-en/releases/tag/v1.0).
- **What the game is made of:** no dialogue text at all. The story is about 6.9 hours of voice (940 clips), so the job is
  subtitles drawn at runtime, plus redrawing pictures. The only real string is the memory-card save title.
- **Done:**
  - Both discs repack byte-identical (`tests/test_identity.py`). `work/discN/tree` stays pristine; changed files go beside it.
  - Subtitle engine (`asm/subs.asm`, `tools/subs.py`, notes in `docs/re/subtitles.md`): draws over scenes, menus, Metamor Land and
    battle films, timed from the disc position, pages long lines by itself. Font: Fusion Pixel 12 px, proportional.
  - Full English build (`python -X utf8 tools/build.py`): puts the `en` column of `script/voice/` and `script/exe.tsv`, all 199
    redrawn English pictures (`tools/letter.py`, `tools/gfx.py`), and the re-encoded English opening movie (`tools/movie.py` ->
    `MET.1`) into both discs. `gfx.replace()` grows overflowing FEY blocks in `STR2000` (`0xE000` table) and scene files
    (`0x2000` table) without losing antialiasing or shortening text; `STR2000@fff0` (story HUD names under the hearts) was found
    during phase 7 spot-checks, added to `docs/re/graphics.md`, and redrawn using `STR2000@e100`'s names.
  - Marker build (`tools/build.py --marker`): every line and picture shows its id. All 525 screens of the tour load
    (`tools/debug/regen.py --marker`, states in `work/states_marker/`).
  - Width gate: `docs/boxes.tsv` has the room of every kind of text, `python -X utf8 tools/boxtext.py` checks it.
  - One-command check (`python -X utf8 tools/check.py`): runs `batches.py lint` (8,991 entries, 0 problems), `boxtext.py` (0
    problems), and all pytest suites including `tests/test_build.py` (`tools/romdiff.py` with EXE write log `work/asm_en/exe_writes.txt`
    plus piece-exact BG.D and unpacked B.D checks, hook branch-target safety, STR.D content-level leaf/offset-table integrity,
    full 199+5 English picture pixel verification + `STR3001@i == STR2005` parity + cast caption top-90-row bounds, `docs/polish.md`
    fully ticked).
  - Phase 7 re-review (r2) I1: `gfx/patches/BG97.png` redrawn, paints only the pixels under the Japanese text.
    r2 Minors (BG85/BG91 smudges, shared `STR.D` test gap) left open.
  - Phase 7 review fixes: fixed `STR3001@c` (palette 58880) and `STR3001@i` (`STR2005` palette) + `headings()` colour wipe;
    committed hand-repaired RGBA patches in `gfx/patches/` for episode title cards (`BG85`, `BG88`, `BG91`, `BG97`, `BG100`, `BG103`);
    changed `STR2003_22` to "Load?", raised `STR2003_06` "Page" so `g` is unclipped, expanded `STR4040_06` to "Best subject:",
    moved title-screen subtitle to row 206 above the copyright lines, and added `gfxdump.py`/`fey.py`/`transcript.py`/`gfx/patches/`
    to `letter.stamp()`.
  - Both English discs pass `emu.py --smoke` and `tools/debug/regen.py` (315/315 disc 1 + 214/214 disc 2, including all 4 edited
    saves; fresh English savestates in `work/states/d1` and `d2`).
  - Phase 8 (QA in the emulator): built `tools/tour.py`, `tools/qa_sheets.py`, and `docs/visual-qa-brief.md`; captured 185 QA
    sheets/frames (44 paired EN|JP against `work/qa/tour_jp/`), verified via `vqa.py antigravity:gemini-4-neon-high` (full
    round 1 + 135-sheet round 2 re-review after fixes). Fixed 14 verified defects: `BD@600t` clipped HUD digit `0` in all
    battles (`letter.trust()` `x=35..60`, `TIGHT` 12px); missed survey row `EXE@4bb98` battle loading `"ロード中"` redrawn as
    `"Loading"` in `tools/build.py` (logged in `exe_writes.txt`); `STR116` Next Episode Preview centred at `x=64..255`
    (fixed off-centre + `x=263` wrap sliver); `STR2000@e100` HUD pill clear rect widened to `239` (removed katakana slivers);
    `STR2003` `Saves` dakuten rows cleared; `STR1004_05` keyword padding; `STR101@493c` cast caption clamped to `[8, width-8]`;
    `BG94/97/100/103` title card sizing; `BG106/109` end card mask tightened; `STR3001@c` Music Collection heading raised to
    `y=51`; `STR3001@d` Metamor Profiles erase mask widened; `STR5004` disc-swap line 2 centred; `STR4010..4210` profile right
    margin `290` + `cards()` switched to `order[1]`; stress-save Load route fixed to open real Load menu page 1 & 2. Rebuilt
    (`d1` sha1 `11a0d628f9e481975f55a5ad6a9380601ee259d4`, `d2` sha1 `18de88f14efe453ca73bd93b90847b7b63134d8b`), passed
    `tools/check.py`, smoke, `regen.py`, `ocr_jp.py` (1,078 frames, 0 unexpected Japanese), `inkbox.py` (`load_ask`,
    `save_ask`, `save_over` all exit 0), `subwatch.lua` (0 `SUBS DAMAGED`), and `qa_gate.py check` (185/185 ok/fixed).
- **The script (all English, every chapter reviewed `ok`):**
  - `script/voice/S001-S008.tsv`: 7,904 spoken lines with times and speaker. `movies.tsv`: 252 more in the battle films and
    the opening. How the Japanese was made and its marks (`-`, `(?)`, `／`): `docs/re/voice.md`.
  - `script/graphics/*.tsv`: 834 texts inside pictures; ids and layouts in `docs/re/graphics.md`. `script/exe.tsv`: the save title.
  - Save slots say "Episode 1": `asm/subs.asm` and the English `STR2003` picture are both in the build.
  - Empty `en` on purpose: STR6999@297e5_04 (CUBE), STR2002_08 (???), STR3013_07 (5 vs 1): drawn as they are.
  - Review: line and story review were one pass (`docs/reviewer-brief.md`); verdicts in `work/qa/story/`, fixes in `docs/polish.md`
    (all ticked). After a script edit: `batches.py lint`, `boxtext.py`, and a new verdict for the chapter.
- **English pictures:** `python -X utf8 tools/letter.py` draws all 199 pictures into `work/gfx/en/` (input-hashed stamp skips
  unchanged runs). Six parts of 3001 are not drawn: five have no Japanese, `@h` is the title logo with ★デラックス★, which stays (D5).
- **English opening movie:** `python -X utf8 tools/movie.py` writes `work/movie/MET.1` (2 min, only after a change; stamp-cached).
- **Phase 9 done:** `python -X utf8 tools/release.py --version 1.0 --force` -> `release/Metamor_V_Deluxe_EN_v1.0.zip` (two
  xdelta patches + `docs/zip/README.md`), published (D12). Four agent playtesters covered every chapter; reports and
  rulings in `docs/bugs.md`. The playtesters sampled frames, so short lines were not all seen; `s695`, `s802`, `s890` not played.
- **Next:** nothing required. `build/` and most of `work/` were deleted after publishing (`tools/clean.py`): fetch the emulator
  tools again (AGENTS.md, Fresh clone) and build before any check. Speech-recognition output and notes: `work/saves/pre-clean/`.
  - Optional cosmetic polish noted during Phase 8 (see `docs/re/graphics.md` & `work/qa/verdicts/recheck_p8.tsv`): `s801`
    Metamor Land gallery still (one of `BG.D 121-136`) partial school-gate pillar plaque `かも` behind Moeko; faint
    erasure/corkboard speckles on `BG106/109/91` and profile cards; flat green rect behind `Scene`/`Saves` in `STR2003`
    (`Scene01` spacing); `STR2000@3bdea` gap before keyword pill; `BG139` tiny unreadable notebook squiggles.
  - The movie makes each disc's patch carry about 49 MB (25 MB packed): see D10 (`MAX_CARRY_MB = 52`).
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
  who knows Japanese could check the `(?)` lines (`grep "(?)" script/voice/*.tsv`; audio in `work/voice/ID.wav`, made by `tools/voice.py`).
