# Memory card

Save routine `0x800305D4`, load `0x8002FD4C`. One block named `BISLPS-01626 MTMFIVE`, shared by both discs. **Verified**: rebuilding a
slot with `tools/debug/save.py` gives the bytes the game wrote; edited cards load to their eyecatch on both discs
(`tools/debug/regen.py`).

| Offset in the block | Holds |
|---|---|
| 0x000 | `SC` header, title, icon (three frames) |
| 0x204, 0x205 | page and row the cursor was on |
| 0x206 | 18 bytes: slot used (1; the game sets 3 when the sum is wrong) |
| 0x218, 0x22A, 0x23C, 0x24E | 18 bytes each: episode, eyecatch number, times saved, disc (1 = disc 2). Shown in the list |
| 0x280 | endings seen (6 bytes: the medals; all six open メタモルランド), then 20 profiles |
| 0x300 | 18 slots of 0x80 bytes |

Slot (same layout as the live state at `0x801F7000`):

| Offset | Holds |
|---|---|
| 0x00 | 4 x u16 trust: 捺紀, もえ子, 麗子, くるみ order as on screen; starts at 100, the game caps it at 700 |
| 0x08 | u32 address of the eyecatch op in the scene (`0x80150000` + offset) |
| 0x0C | u16 scene id |
| 0x0E | u16 background shown |
| 0x10 | 4 x u16 backgrounds loaded |
| 0x18 | 12 bytes: keywords found |
| 0x24 | episode |
| 0x25 | eyecatch number |
| 0x26 | last choice (op 2F) |
| 0x27, 0x28, 0x2B | mono, cursor picture, vibration |
| 0x29 | last partner choice (op 08) |
| 0x2A | value of op 10 |
| 0x2C | times saved (99 at most) |
| 0x2D | sum of bytes 0x00-0x2B |

**A save stores a bytecode address.** If a build moves code inside a scene, saves made on the original or on an earlier
patch resume at the wrong op: keep every scene's eyecatch offsets, or add code only after the last one.
