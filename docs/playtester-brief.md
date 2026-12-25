# Playtester brief - Himitsu Sentai Metamor V Deluxe

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo, no
git, no subagents. The moment you find an issue, append its checklist line (format under Report) to `SESSION/report.md`
with your file-write tool; then return the whole report as your final message. If the write is refused, keep going.

## Inputs (in your dispatch)
ROM (`.cue`), your own session dir, the start states to use (`work/states/d1|d2/<name>.sstate`, one new session dir per
state, `--state FILE` on the first call), and a turn budget. Known cosmetic items are in `docs/status.md`: don't report
them again. `glossary.md` has the names.

## The loop (run from the repo root)
```
python -X utf8 C:/Users/Nathan/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/scripts/play.py SESSION --rom ROM --state STATE --wait 300
python -X utf8 .../play.py SESSION --wait 600 --every 150     # watch a scene: sheets of frames
python -X utf8 .../play.py SESSION circle                     # press
```
Each call prints one PNG path: read it before the next press. Read long files in parts.

## Genre notes
- An interactive anime: scenes are voiced video-like sequences with English subtitles; they advance on their own, so use
  `--wait` with `--every`. At times the game asks for a choice or input (keywords, menus, battles): try the buttons
  (circle / cross confirm, d-pad moves, start pauses). Save prompts appear between episodes.
- There is no dialogue box: all text is subtitles or drawn pictures. Japanese voices are intended.

## Watch for
Japanese left on screen (the title logo is intended), garbled or clipped text, subtitles that stay too long, overlap a
picture's text or cover it, two subtitles on top of each other, names unlike the glossary, typos, a choice whose text
does not fit what happens, freezes, black screens, input that does nothing.

## Report
### Route
What you reached and the last step number.
### Issues
Most severe first: `- [ ] step NNNN - severity (blocker|text|wording) - screen - what is wrong - "quoted text"`
### Notes
Controls and screens learned.
