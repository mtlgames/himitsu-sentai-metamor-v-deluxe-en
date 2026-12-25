# Himitsu Sentai Metamor V Deluxe - English translation v{VERSION}

Unofficial English fan translation of the PlayStation game (Mainichi Communications, 1998), 2 discs.
Voices stay Japanese with English subtitles; menus, pictures and the opening movie are in English.
The title logo stays Japanese.

## What you need

Your own dump of both Japanese discs (.bin + .cue). No game data is included, and patched discs must not be shared.

Original discs:

```
{BASE}
```

Patched result:

```
{PATCHED}
```

## How to patch

Use [xdelta3](https://github.com/jmacd/xdelta-gpl/releases) (or Delta Patcher) once per disc:

```
xdelta3 -d -s "Himitsu Sentai Metamor V Deluxe (Japan) (Disc 1).bin" Metamor_V_Deluxe_EN_v{VERSION}_Disc1.xdelta metamorv_d1_en.bin
xdelta3 -d -s "Himitsu Sentai Metamor V Deluxe (Japan) (Disc 2).bin" Metamor_V_Deluxe_EN_v{VERSION}_Disc2.xdelta metamorv_d2_en.bin
```

Copy each disc's `.cue`, name it `metamorv_dN_en.cue`, and change the file name in its `FILE` line to match.

## Playing

- Start the game from a cold boot. Savestates made on the Japanese discs show Japanese pictures and no subtitles.
- Memory-card saves work.
- Tested in the PCSX-Redux emulator only, not on a real console.

## Known issues

- The English script was made by speech recognition and machine translation with review; nobody who knows Japanese has
  checked it by ear, so some lines may be wrong.
- A few small leftovers in background pictures (faint erasure speckles, one partial plaque in the Metamor Land gallery).

## Credits

Translation and tools: mtlgames, with extensive AI assistance (Claude by Anthropic). Fonts: Fusion Pixel, Barlow Condensed, M PLUS Rounded 1c (all OFL 1.1).
Himitsu Sentai Metamor V Deluxe is (c) Mainichi Communications and Feycraft; this project is not affiliated with them.
