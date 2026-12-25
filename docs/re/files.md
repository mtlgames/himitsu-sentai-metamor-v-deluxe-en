# Files, index tables, compression, free space

Prior work: a web search on 2026-12-25 found no English patch, tools or format notes for this game. romhacking.net was not
checked by hand.

Tools: `tools/discdata.py` (index tables), `tools/fey.py` (compression), `tools/gfxdump.py` (render everything).
RAM address = EXE file offset + 0x8000F800.

## Files

| File | Discs | Holds | State |
|---|---|---|---|
| `SLPS_016.26` / `.27` | 1 / 2 | EXE, 411,648 bytes. **Byte-identical on both discs** | verified: same SHA-1 |
| `STR.D` | 1, 2 (differ) | scenes and most graphics, by file id. 154 files on disc 1, 189 on disc 2; the 83 on both are identical | verified: compared |
| `BG.D` | same on both | 174 slots of 0x10000 bytes: backgrounds and full-screen pictures (`graphics.md`) | verified: rendered |
| `B.D` | same on both | battle graphics and palettes, FEY blocks | verified: rendered |
| `S001`-`S008.SXA` | 1-3, 7, 8 on disc 1; 4-6, 8 on disc 2 | voice clips (`voice.md`) | verified |
| `MET.1` | same on both | opening movie, 320x240 MDEC at 15 fps, 18.9 kHz mono XA | verified: ffprobe, frames viewed |
| `BM.1` | 1, 2 (differ) | battle movies back to back, same format | verified: frames viewed |
| `SND.DAT` | same on both | sound effects and sequences | guess: from its name and size |

The EXE also names `\M001.KAO;1`, which is on neither disc: leftover.

## STR.D index (verified: every row lies in its file, every block found decodes)

12-byte rows in the EXE: u16 id, u16 unused, u32 offset, u32 size. Disc 1 at `0x80059DD0`, 0x9A rows; disc 2 at
`0x8005A508`, 0xBD rows. A file can grow only if the rows after it (and `STR.D`) move, so the build must rewrite both
tables in **both** copies of the EXE, keeping the two EXEs identical: `discdata.pack_str()`. Files are whole sectors, back
to back in table order, with no gaps (verified: `tests/test_identity.py`).

File read is `0x800235FC`; block loader `0x80037740`; decompressor `0x80037468`; libgpu `LoadImage` `0x8003F5A4`.

## FEY compression (verified: all 3,495 blocks decode; `tests/test_recon.py` round-trips)

Header `FEY` + type byte (1 or 2). `fey.compress()` writes type 2 and decompresses back to the same bytes; it does not
reproduce the original packer's bytes. `compress_pairs()` writes type 1; `compress_tight()` does too, slower, and packs smaller
than the game did, so a redrawn picture fits its old place. Raw 512-byte palettes often sit right before a block.

FEY block offset tables (verified across all 127 scenes, `STR2000`, and in-game `regen.py`):
- Scene files `101`-`799`: 128 little-endian u32 offsets at `0x2000`-`0x21FF`, relative to `0x2800` (pointing to the FEY block
  or to its preceding 512-byte palette). Loads at `0x80150000`, RAM budget `0xA6000` (before the save block at `0x801F6000`).
- `STR2000`: 64 little-endian u32 offsets at `0xE000`-`0xE0FF`, relative to `0xE100` (46 entries used). Loads at `0x80100000`,
  RAM budget `0x50000` (before scene loads at `0x80150000`). `gfx.replace()` grows overflowing blocks in these indexed files
  and updates their tables cleanly (`tests/test_gfx.py`).

## Free space

- RAM `0x800B2280-0x800CA000` (97,664 bytes): filled with 0xA5 and never written on six routes (story, battle, zukan,
  music, load, the locked `???` button), `tools/debug/ramtrap.lua`. With the subtitle engine in it
  (`0x800B2300-0x800BE000`), `subwatch.lua` saw no overwrite in Metamor Land, the disc swap, the credits, and an ending and a
  battle of disc 2 either.
- EXE zero runs (`0x80071FDD`, 4,203 bytes; `0x800733D8`, 1,056) are candidates only. Not trapped.
- Disc: 229,021 and 202,716 sectors used of about 333,000, so there is room for bigger files on both.
