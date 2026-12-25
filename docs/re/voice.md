# Voice

The whole story is spoken with **no on-screen dialogue**, so subtitles are the main job of this translation.

## Clips (`tools/discdata.py`)

- `0x8005E6DC`: eight 12-byte rows, one per `S00n.SXA`: pointer to the group table, pointer to the clip table, count
  (low byte). Clip rows are 12 bytes: u32 id, u32 unknown, u32 size. Group = index / 32, channel = index % 32; the group
  table gives a byte offset, divided by 2336 for the sector. **Verified**: `tests/test_recon.py` plus the length match
  below.
- 940 clips, 32 XA channels interleaved, 18.9 kHz mono, 0.2133 s per sector. Seconds = size / 2336 x 0.2133. Clip 1001
  gives 52 s and its scene waits 51 s.
- **About 6.9 hours** in total by those sizes. Clips per file: 94, 123, 121, 157, 103, 105, 165, 72.
- Ids: file x 1000 + n. A few use n >= 900.
- Voice play routine `0x80038428`, movie play `0x8003A8AC`.
- 22 clips are played by no scene, all in the menus: 8110, 8201-8217, 8219, 8223, 8224, 8226. The 82xx ones are the lines of the メタモル図鑑 profiles (read in the code: table at `0x80059CBC`, 21 x u16, exactly these 21, one
  per profile, played with circle on an open card). 8110 is the title call (`0x800174E0` case 5). Six story lines
  (1084, 2117, 3112, 4147, 5098, 7154) play only after the best battle result (op 27, way 1).
- To hear or see a clip: `clip_<id>` or, in its scene, `s<scene>_c<id>` (`scenes.md`, Warps).

## Spoken movies

- `MET.1`: opening, a song. Whether lyrics get subtitles is a phase 6 choice.
- `BM.1`: 119 short films. **Seven ids are a different film on each disc** (1002, 1010, 1102, 1202, 1302, 1402, 9000); disc 2's
  is called `film_IDd2` here. 9005 runs straight on into 9003: one spoken line crosses the cut. Index in the EXE: disc 1 `0x8005E74C` (66 rows), disc 2 `0x8005E95C` (59), 8-byte rows: u32 film
  id, u32 byte offset (sector x 2336). They carry spoken lines: attack names, shouts, and the long finale films 9000-9005
  (カラードジェネシス). **Verified** with speech recognition; `discdata.films()` splits them.

## The voice script: `script/voice/*.tsv`

One row per spoken line: `id` (clip_line), `start` and `end` in seconds from the clip's start, `who`, `ja`, `en`. `ja` = `-`: no words
(breath, noise). `(?)` at the end: not sure what was said. `／`: the second speaker's words start here. Nobody has checked the
transcript by ear. How it was made, all resumable:

1. `tools/voice.py`: every clip and film to `work/voice/ID.wav`.
2. `tools/transcribe.py large`, then `anime`: two speech recognisers, which make different mistakes.
3. `tools/transcript.py draft`: lines cut at pauses, sentence ends and speaker changes. The speaker comes from the mouth
   animation in the scene code (`tools/speakers.py`, faces named in `script/pictures.tsv`), or from the voice print
   (`tools/voiceprint.py`: 93% right on lines it had not seen, 99% when its lead is clear).
4. `split`, agents following `docs/transcript-brief.md`, `check`, `merge`. `gaps` finds sound that got no line; where its words
   turned out to be in the line next to it, `merge` stretches that line over the sound. Rows can last over 4.5 s and hold long
   text: the subtitle tool has to page them.

**`script/voice/` is now the source: edit it directly.** Running `merge` again would undo Japanese fixed there by hand, and a new
`gaps` would lose the line that crosses from film 9005 into 9003 (added by hand).

`script/voice_gaps.txt` lists the sound that has no line on purpose; `tests/test_extract.py` fails on any other.

## Subtitle plan for phase 5 (not built yet)

Draw text at runtime over the scene, timed from the clip being played, in the free RAM in `files.md`. Burning text in is
not possible for scenes: they are composed live, not video. For `BM.1` and `MET.1`, burn in and re-encode the frames
(`references/platform-ps1.md` §FMV subtitles). Transcripts have to come from speech recognition checked by ear.
