# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md (Step 0.3): the PCSX-Redux window can't be proven to take keyboard input by an unattended agent (it needs focus); `emu.py --selfcheck` proves pad input only.
- setup.md (selfcheck): the default `--frames 900` lands on a black screen in this game; use `--frames 2600` (opening movie, Start skips it).
- graphics.md (survey): a picture that shows fine vertical stripes when drawn as 8bpp is 15-bit direct colour at half the width: there is no palette to look for.
- graphics.md (survey): `ocr_jp.py` crashes (`ResizeImgError`) on very narrow images, and hundreds of sprites take over 6 minutes; drop duplicates, slivers and character sprites first, then run a few parts at once.
- emulator-qa.md (warps): `warp.lua` finishes boot+warp around frame 1066, so `RUN=1` captures need >= 3000 frames to reach voiced subtitles, previews, or battle films.
- graphics.md (survey): the battle loading banner (`ロード中` + gold bar) is a separate FEY type-2 block inside the EXE (`0x4BB98`, 1711 B -> 512B pal + 64x48 8bpp), not `STR9999`.
- translation.md (voiced FMV): text burnt over movie frames by a guessed fade level draws past scene cuts onto the next picture; end each caption range before the cut and check the transition frames.
- translation.md (voiced FMV): subtitles of a title read aloud cover the title card's own English; suppress them.
- pipeline.md (release): re-touring after a picture change can surface old leftovers a new review pass flags; budget a few rounds.
