# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- SKILL.md (Step 0.3): the PCSX-Redux window can't be proven to take keyboard input by an unattended agent (it needs focus); `emu.py --selfcheck` proves pad input only.
- setup.md (selfcheck): the default `--frames 900` lands on a black screen in this game; use `--frames 2600` (opening movie, Start skips it).
- graphics.md (survey): a picture that shows fine vertical stripes when drawn as 8bpp is 15-bit direct colour at half the width: there is no palette to look for.
- graphics.md (survey): `ocr_jp.py` crashes (`ResizeImgError`) on very narrow images, and hundreds of sprites take over 6 minutes; drop duplicates, slivers and character sprites first, then run a few parts at once.
