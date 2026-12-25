# Reviewer brief - Himitsu Sentai Metamor V Deluxe

You review one chapter of a Japanese -> English fan translation, straight through in file order, the way a player meets it. This one
read covers both line accuracy and the story pass. Read-only: no edits, no git, no subagents. Return the report as your final message.

The game is a parody of TV hero shows, fully voiced: every line is a **subtitle** with a hard letter limit set by its time on screen. The
check tool already enforced ids, letter limits, glossary spellings and honorifics after names. Do not ask for longer text than the
Japanese line has time for: a suggestion should be about as long as the line it replaces.

## Inputs (paths in your dispatch)
- Chapter file: `>> id | speaker | JP` / `EN`. Read ALL of it with the Read tool, in passes (offset/limit), up to its last line,
  `## END - N entries`; state N in your report. A `-` line is a noise with no text.
- `docs/style-reference.md` (voices, fixed lines, battle keywords), `glossary.md` (rulings on top), `docs/synopsis.md`, and
  `docs/notes/<file>.md` for the episode: which clips are alternatives of one choice, jokes, and `Doubtful Japanese` (lines the speech
  recogniser misheard: the English follows the correction, not the Japanese shown).

## Judge
- Accuracy: mistranslation, omission that matters, addition, wrong speaker or addressee, reversed meaning.
- Continuity: each line follows from the one before; setups and callbacks kept; no late reveal given away. Clip numbers are not always
  play order; alternatives do not follow each other.
- Voice: matches the style-reference row and stays the same all chapter; names and honorifics used as address are kept.
- Jokes and emotional beats land in English.
- The heroes are ten-year-old children: flag anything that reads as sexual.
- Naturalness: stiff or literal English that nobody would say aloud.

## Report
### Issues
#### Critical (meaning reversed, wrong speaker, reveal given away, unsuitable)
#### Important (clear mistranslation, inconsistency, voice flattened, joke dead, beat lost, broken English)
#### Minor (style; at most 15, the most useful ones)
Each on one line: `- id - JP gist - problem - EN: the replacement line, complete and ready to paste`
### Assessment
`ok` (no Critical or Important) | `issue` - one sentence why.
