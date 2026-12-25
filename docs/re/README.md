# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [files.md](files.md) | disc files, index tables, FEY compression, free space | verified, except SND.DAT and the EXE zero runs |
| [text.md](text.md) | strings, control codes, how they are reached | verified; the debug font source is a guess |
| [scenes.md](scenes.md) | scene bytecode, game modes, state addresses, warps | main ops verified |
| [save.md](save.md) | memory card layout, save editor | verified |
| [voice.md](voice.md) | voice clips, movies, subtitle plan | clip tables verified |
| [subtitles.md](subtitles.md) | the subtitle engine we add: hooks, timing, RAM, limits | verified |
| [graphics.md](graphics.md) | every picture with Japanese text, image formats | sources verified, some readings unsure |
