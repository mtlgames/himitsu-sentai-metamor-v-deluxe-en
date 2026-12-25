# Translator brief - Himitsu Sentai Metamor V Deluxe (PS1, 1998)

You translate part of the Japanese script into English for a fan patch: a comedy adventure about five ten-year-old schoolgirls who grow
into the hero team Metamor V, a loving parody of TV hero shows. **Everything is spoken: your lines are subtitles.**
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all
translation yourself; do not dispatch subagents. Read files over ~4 KB with the Read tool in parts (offset/limit); shell output gets cut.

## Read first
1. `docs/style-reference.md` - voices, fixed lines, battle keywords.
2. `docs/notes/<file>.md` for the episode of your batch (`S001.md`, `movies.md`, ..): plot with clip ids, which clips are alternatives,
   voices, jokes, and `Doubtful Japanese`: lines the speech recogniser misheard. Translate what was meant.
3. `glossary.md` - binding names and terms; `docs/synopsis.md` - who is who, and the reveals not to give away early.
4. `work/notes/keywords.txt` - grep your clip ids: these lines must contain the button's English word.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>soft/hard limit<TAB>Japanese`. id = clip_line (`1007_06`); form `sub` = subtitle, `pic` = text in a picture.
The limit is in letters: soft = comfortable to read while the line is spoken, hard = the check fails above it. Aim at soft. Lines run in
the order of the file, which is mostly but not always story order. Long sentences are often cut across several rows at the speaker's
pauses: make the pieces read on, in the order he says them. `(?)` = not sure what was said; `／` = the second speaker starts here.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`; also é ñ ♪. Lines wrap by themselves.
- Two speakers (`／`): `- First line.\n- Second line.` (a literal backslash-n).
- `|` starts a new page; only for a long line whose joke needs the pause.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. A glossary finding on a line
where the word really means something else (a pun, a different 成長): rephrase so that it passes naturally, or report it.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. When the time is too short,
  drop filler (well, you know, repeated names) before content.
- Keep the speaker audible (style reference). A line any of the five could have said is a mistake.
- Jokes have to land in English without notes; replace a pun with a pun.
- Noises and cries as English cries: "Aaah!", "Ngh...", "Eek!". はい by role: "Yes!", "Right!", "Yes, sir!".
- Honorifics kept (-san, -chan, -kun), given name first. Never replace a name used as address by "you".
- The heroes are children, grown form included: nothing may read as sexual.
- Same Japanese in the same situation, same English (alternative clips repeat lines).

## Pictures (`pic`)
Short label style, no final period unless the Japanese is a sentence. Menu words: ロード Load, セーブ Save, はい Yes, いいえ No.
Real staff names: given name first, Hepburn without macrons.

## Consistency
Never edit `glossary.md` or `script/`. For a recurring term not in the glossary, pick a form, keep it, and report it.

## Report (reply with only this)
Batches done and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`. At most 25 lines.
