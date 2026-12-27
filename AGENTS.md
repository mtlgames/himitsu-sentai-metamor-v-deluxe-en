# Himitsu Sentai Metamor V Deluxe (PS1, 2 discs) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> `build/metamorv_d1_en.cue`/`.bin` and `build/metamorv_d2_en.cue`/`.bin` (checks the dumps against `rom.sha1` first)
- Marker:   `python -X utf8 tools/build.py --marker`  -> `build/metamorv_dN_marker` (every text shows its id); `python -X utf8 tools/boxtext.py` checks every text against `docs/boxes.tsv`
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/metamorv_d1_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title menu; same route works on disc 2)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/metamorv_d1_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='s105_c1025'" --var RUN=1 --frames 3000 --sheet --shot-every 300` (names in the script's header; never ask the user to play to a scene)
- States:   `python -X utf8 tools/debug/regen.py [--resume]` (all scenes of both discs + edited saves, ~6 min; states in `work/states/d1|d2`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (phase 9 adds it; patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`; then `fetch_emu.py` (skill `scripts/`) for `pcsx`, `psx-bios`, `mkpsxiso`, `xdelta3`, `armips`; copy `tools/emu-config/pcsx.json` into `tools/pcsx/`; unzip jPSXdec 2.0 (https://github.com/m35/jpsxdec/releases, needs Java) so that `tools/jpsxdec/jpsxdec_v2.0/jpsxdec.jar` exists.

## Paths
- Original discs: `rom/Himitsu Sentai Metamor V Deluxe (Japan) (Disc 1|2).bin/.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked files: `work/disc1/tree`, `work/disc2/tree` (made by the build; keep pristine).
- Emulator: PCSX-Redux QA fork qa-2 in `tools/pcsx/` (gitignored; version and URL in its `SOURCE.txt`; settings in `tools/emu-config/`). BIOS `tools/bios/scph5500.bin`, used automatically. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Both discs ship: every text or graphics change goes into both unless the file exists on only one.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
