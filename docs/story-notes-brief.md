# Story-notes brief: read the Japanese script before anyone translates it

Himitsu Sentai Metamor V Deluxe (PS1, 1998): a comedy adventure about five ten-year-old schoolgirls who turn into the hero team
Metamor V, played as a parody of TV hero shows. Every line is spoken; `script/voice/S00N.tsv` holds the transcript, one row a
line: `id start end who ja en`. S001-S006 are episodes 1-6, S007 the special episode, S008 endings and menu lines, `movies.tsv` the
battle films. The transcript came from speech recognition, so odd words may be misheard.

Read every line of the files named in your dispatch (Read in parts of about 250 rows; whole reads get cut). `glossary.md` has the
cast. Do not translate, do not edit anything under `script/`, `tools/` or `docs/`, do not start other agents.

Write one file per script file, `work/notes/<file>.md`, with your file-write tool, in English, at most 90 lines:

1. `## Plot`: what happens, in clip order, with the clip ids of each scene (`2001-2009: ...`). Say where clips are alternatives of
   one choice (the player answers strong, weak or calm) rather than a sequence. Name who is disguised, lying or hiding something, and
   where it comes out.
2. `## Voices`: for each main speaker, the Japanese markers that carry the voice (pronoun, endings, pet phrases) with 2-3 quoted
   lines and their ids, girl form and transformed form separately where they differ. How each one addresses the others.
3. `## Terms`: a table `| JP | proposed EN | ids | note |` of every place, attack, weapon, catchphrase, title, organisation, food, show
   or made-up word that comes up in more than one line or matters to the plot. Romanise names in Hepburn without macrons, given name
   first. Real people and shows: say who they are.
4. `## Jokes`: puns, parodies and running gags a translator could miss, with ids and what makes them funny.
5. `## Doubtful Japanese`: ids where the recogniser clearly misheard, with what the line should be and why. Only clear cases.

Report (reply with only this): files written, and up to five things the person writing the glossary has to know.
