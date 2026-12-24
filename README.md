# Himitsu Sentai Metamor V Deluxe English translation

Unofficial English fan translation of **Himitsu Sentai Metamor V Deluxe** (PlayStation, Mainichi Communications, 1998):
the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

In progress; see `docs/status.md`.

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, system messages | Not started |
| Title screen, graphics with text | Not started |
| Voiced movies, credits | Not started |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched discs

Needs Python 3.12+, [mkpsxiso](https://github.com/Lameguy64/mkpsxiso/releases) unpacked into `tools/mkpsxiso/`, and your
own dump of both Japanese discs.

```sh
git clone https://github.com/mtlgames/himitsu-sentai-metamor-v-deluxe-en
cd himitsu-sentai-metamor-v-deluxe-en
# copy your dump (.bin and .cue) to rom/:
#   Himitsu Sentai Metamor V Deluxe (Japan) (Disc 1).bin  538657392 bytes, SHA-1 9a3c7136fa68a646134ea9385aadfc3882204bb6
#   Himitsu Sentai Metamor V Deluxe (Japan) (Disc 2).bin  476788032 bytes, SHA-1 2fc09e82eafa3d91b6e9f2fdd1b24303a3a58097
#   (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py       # -> build/metamorv_d1_en.bin/.cue and build/metamorv_d2_en.bin/.cue
python -X utf8 tools/check.py       # tests
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Himitsu Sentai Metamor V Deluxe is (c) Mainichi
Communications and Feycraft; this project is not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
