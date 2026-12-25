; Subtitles over the running game (docs/re/subtitles.md). Assembled by tools/build.py onto the EXE, grown to PAYLOAD_END.
; Voice clips are timed by the CD sector the game reads back anyway (150 a second), battle films by their frame number.
.psx
.open EXE_IN, EXE_OUT, 0x8000F800

PAYLOAD      equ 0x800B2300      ; free RAM, docs/re/files.md
TEXBUF       equ 0x800BE000      ; 31 rows of 128 bytes: two text lines of 15 rows, then the two palettes
SCENE_BUF    equ 0x800BF000      ; subtitles of the loaded scene, copied out of its STR.D file
SCENE_MAX    equ 0x5800

; the game's variables (gp = 0x80073BE8)
VOICE_STATE  equ 0x468           ; 2 seeking, 1 playing, 0 idle, negative = something else has the drive
FILM_STATE   equ 0x46C
VOICE_START  equ 0x458           ; first sector of the clip
VOICE_NOW    equ 0x488           ; sector under the head
FILM_FRAME   equ 0x4C8           ; frame number from the movie sector header, from 1; 0 = still seeking
LABEL_ON     equ 0x80073EF5      ; story: a place name, keyword message or choice label is on rows 168-183
TITLE_STATE  equ 0x80073D75      ; title mode: 0..8 = title screen (PRESS START BUTTON + copyright), 10+ = menus

DrawOTag     equ 0x8003F8EC
LoadImage    equ 0x8003F5A4
LoadStrips   equ 0x8003AAB4      ; copies the decoded film frame to the back buffer

LINE_ROWS    equ 15
STORY_BOTTOM equ 184             ; the story picture ends there; names and hearts below
TITLE_BOTTOM equ 206             ; title screen: between PRESS START BUTTON and the copyright lines
OTHER_BOTTOM equ 226
FILM_KEY     equ 0x4000          ; film ids share the key space with clip ids (1001-8403)

; ---------------------------------------------------------------- hooks
.org 0x80016190                  ; title mode, end of the frame: jal DrawOTag
    jal   hook_title
.org 0x80030DFC                  ; story mode, the same
    jal   hook_story
.org 0x800363B4                  ; battle mode with a film on: jal LoadStrips
    jal   hook_film
.org 0x80038428                  ; play voice clip a0
    j     hook_voice_start
    nop
.org 0x80038940                  ; play battle film a0, a1 = disc 2
    j     hook_film_start
    nop
.org 0x8002335C                  ; load file a0; 0 = the current scene, to 0x80150000
    j     hook_load
    nop

; ---------------------------------------------------------------- save slots: "Episode" and a digit
; The game: 第 (24 pixels), the number (16), 話 (24), all from row 0 of 2003. Now: 48 pixels from column 0, a digit (8) from
; column 90h on, and the empty piece (8) that ends 特別篇. The same 64 pixels as before.
.org 0x8001B088                  ; load screen of the title menu
    addiu s0, zero, 0x30         ; width of the first piece
.org 0x8001B10C
    addiu v0, zero, 0x7C         ; x of the digit
.org 0x8001B118                  ; was a second lui at, 0x8007
    addiu s0, zero, 8
    sh    s0, 0x3D92(at)         ; width
.org 0x8001B138
    sll   v1, v1, 3
    addiu v1, v1, 0x90           ; column
.org 0x8001B154
    addiu v0, zero, 0xA0         ; the end piece: column, x, row; its width is s0
.org 0x8001B160
    addiu v0, zero, 0x84
.org 0x8001B180
    sh    s6, 0x3D90(at)
.org 0x8002C308                  ; save screen of the story: piece(n, column, row, width, height, x, ..)
    addiu a3, zero, 0x30
.org 0x8002C334
    addiu a3, zero, 8
.org 0x8002C34C
    addiu v0, zero, 0x7C
.org 0x8002C368
    sll   a1, a1, 3
.org 0x8002C370
    addiu a1, a1, 0x90
.org 0x8002C378
    addiu a1, zero, 0xA0
    addiu a2, zero, 0x10
    addiu a3, zero, 8
    addiu v0, zero, 0x84

; ---------------------------------------------------------------- payload
.org PAYLOAD
    .ascii "SUBS"
scene_ptr:   .word 0             ; SCENE_BUF once a scene with subtitles is loaded (warp.lua's clip viewer sets it too)
current:     .word 0             ; pages of the clip or film being played, 0 = none
shown:       .word 0             ; page in the texture, 0 = none
shown_y:     .word 0
resident_p:  .word resident

PALETTE_1    equ (510 << 6 | 256 >> 4)
PALETTE_2    equ (510 << 6 | 272 >> 4)
.macro packet_tag, words, next
    .word (words << 24) | (next & 0xFFFFFF)
.endmacro
.macro sprite, next, palette, v              ; 20 bytes: x +8, y +A, width +10
    packet_tag 4, next
    .word 0x65FFFFFF
    .word 0
    .byte 0, v
    .halfword palette
    .halfword 0, LINE_ROWS
.endmacro
packets:                         ; render writes positions and widths
    packet_tag 3, packet_lines
    .word 0x01000000             ; drop the texture cache
    .word 0xE1000414             ; texture page 256,256, 4 bits
    .word 0xE2000000             ; no texture window
packet_lines:
    sprite packet_lines + 0x14, PALETTE_1, 224
    sprite packet_lines + 0x28, PALETTE_2, 224
    sprite packet_lines + 0x3C, PALETTE_1, 224 + LINE_ROWS
    sprite 0xFFFFFF,            PALETTE_2, 224 + LINE_ROWS

; ---------------------------------------------------------------- code: nothing from here on is ever written

hook_title:
    lui   a1, hi(TITLE_STATE)
    lbu   a1, lo(TITLE_STATE)(a1)
    nop
    sltiu a1, a1, 9              ; title screen (before menu): above the copyright lines
    bnez  a1, flip
    li    a1, TITLE_BOTTOM       ; delay slot
    b     flip
    li    a1, OTHER_BOTTOM       ; delay slot
hook_story:
    lui   a1, hi(LABEL_ON)
    lbu   a1, lo(LABEL_ON)(a1)
    nop
    bnez  a1, flip
    li    a1, STORY_BOTTOM - 16  ; delay slot: above the label
    li    a1, STORY_BOTTOM
flip:
    addiu sp, sp, -0x20
    sw    ra, 0x18(sp)
    jal   DrawOTag
    sw    a1, 0x10(sp)
    lw    t0, VOICE_STATE(gp)
    li    t2, 1                  ; 2 = still seeking: nothing is heard yet
    bne   t0, t2, @@idle
    lw    a0, VOICE_NOW(gp)
    lw    t1, VOICE_START(gp)
    lw    a1, 0x10(sp)
    jal   draw
    subu  a0, a0, t1
    b     @@out
    nop
@@idle:
    lui   t2, hi(shown)
    sw    zero, lo(shown)(t2)
@@out:
    lw    ra, 0x18(sp)
    addiu sp, sp, 0x20
    jr    ra
    nop

hook_film:
    addiu sp, sp, -0x20
    sw    ra, 0x18(sp)
    jal   LoadStrips
    nop
    lw    t0, FILM_STATE(gp)
    lw    a0, FILM_FRAME(gp)
    blez  t0, @@out
    addiu a0, a0, -1             ; -1 while seeking: draw shows nothing
    jal   draw
    li    a1, OTHER_BOTTOM
@@out:
    lw    ra, 0x18(sp)
    addiu sp, sp, 0x20
    jr    ra
    nop

hook_voice_start:
    lw    t1, VOICE_STATE(gp)
    nop
    bnez  t1, @@game             ; the game ignores the call while another clip is on
    nop
    addiu sp, sp, -0x20
    sw    ra, 0x18(sp)
    sw    a0, 0x10(sp)
    jal   lookup
    nop
    lw    ra, 0x18(sp)
    lw    a0, 0x10(sp)
    addiu sp, sp, 0x20
@@game:
    addiu sp, sp, -0x38          ; the two instructions the hook replaced
    j     0x80038430
    move  t0, a0

hook_film_start:
    lw    t1, FILM_STATE(gp)
    nop
    bnez  t1, @@game
    nop
    addiu sp, sp, -0x20
    sw    ra, 0x18(sp)
    sw    a0, 0x10(sp)
    beqz  a1, @@disc1
    sw    a1, 0x14(sp)
    ori   a0, a0, 0x8000
@@disc1:
    jal   lookup
    addiu a0, a0, FILM_KEY
    lw    ra, 0x18(sp)
    lw    a0, 0x10(sp)
    lw    a1, 0x14(sp)
    addiu sp, sp, 0x20
@@game:
    addiu sp, sp, -0x28
    j     0x80038948
    move  t1, a0

; a0 = key -> current. A list: u16 count, count x (u16 key, u16 offset of its pages from the list's start)
lookup:
    lui   t0, hi(scene_ptr)
    lw    a1, lo(scene_ptr)(t0)
    lui   t1, hi(resident_p)
    lw    a2, lo(resident_p)(t1)
    andi  a0, a0, 0xFFFF
    move  v0, zero
@@list:
    beqz  a1, @@next
    nop
    lhu   t2, 0(a1)
    addiu t3, a1, 2
@@entry:
    beqz  t2, @@next
    nop
    lhu   t4, 0(t3)
    lhu   t5, 2(t3)
    addiu t2, t2, -1
    bne   t4, a0, @@entry
    addiu t3, t3, 4
    b     @@done
    addu  v0, a1, t5
@@next:
    move  a1, a2                 ; scene first, then the resident list, then give up
    bnez  a2, @@list
    move  a2, zero
@@done:
    lui   t0, hi(current)
    sw    v0, lo(current)(t0)
    lui   t0, hi(shown)
    jr    ra
    sw    zero, lo(shown)(t0)

hook_load:
    andi  t0, a0, 0xFFFF
    bnez  t0, load_file          ; not a scene
    nop
    addiu sp, sp, -0x20
    sw    ra, 0x18(sp)
    lui   t0, hi(scene_ptr)
    sw    zero, lo(scene_ptr)(t0)
    lui   t0, hi(current)
    jal   load_file
    sw    zero, lo(current)(t0)
    lui   t0, 0x8015             ; the build leaves "SUBS", offset and size behind the scene's bytecode
    lw    t1, 0x1FF0(t0)
    lw    t2, 0x1FF4(t0)
    lw    t3, 0x1FF8(t0)
    li    t4, 0x53425553
    bne   t1, t4, @@out
    addu  t0, t0, t2
    li    t5, SCENE_BUF
    lui   t6, hi(scene_ptr)
    sw    t5, lo(scene_ptr)(t6)
@@copy:
    lw    t1, 0(t0)
    addiu t0, t0, 4
    addiu t3, t3, -4
    sw    t1, 0(t5)
    bgtz  t3, @@copy
    addiu t5, t5, 4
@@out:
    lw    ra, 0x18(sp)
    addiu sp, sp, 0x20
    jr    ra
    nop
load_file:
    addiu sp, sp, -0x38
    j     0x80023364
    sw    s7, 0x2C(sp)

; ---------------------------------------------------------------- draw the page due at time a0, last line ending at row a1
; Pages: u16 start, u16 end, u16 offset of the text from this record, u16 0; sorted; start 0xFFFF ends the list
draw:
    lui   t0, hi(current)
    lw    t1, lo(current)(t0)
    lui   t9, hi(shown)
    beqz  t1, @@none
    nop
    bltz  a0, @@none
    li    t5, 0xFFFF
@@page:
    lhu   t2, 0(t1)
    lhu   t3, 2(t1)
    beq   t2, t5, @@none
    slt   t4, a0, t2
    bnez  t4, @@none
    slt   t4, a0, t3
    beqz  t4, @@page
    addiu t1, t1, 8
    addiu t1, t1, -8             ; found
    addiu sp, sp, -0x18
    sw    ra, 0x10(sp)
    lw    t2, lo(shown)(t9)
    lui   t8, hi(shown_y)
    lw    t3, lo(shown_y)(t8)
    bne   t1, t2, @@new
    nop
    beq   a1, t3, @@ready
    nop
@@new:
    sw    t1, lo(shown)(t9)
    sw    a1, lo(shown_y)(t8)
    jal   render
    move  a0, t1
@@ready:
    li    a0, packets
    jal   DrawOTag
    nop
    lw    ra, 0x10(sp)
    addiu sp, sp, 0x18
    jr    ra
    nop
@@none:
    jr    ra
    sw    zero, lo(shown)(t9)

; ---------------------------------------------------------------- page a0 into the texture, bottom row a1
; The texture is 256 x 30 pixels of 4 bits and holds lines of up to 512: bits 0-1 of a pixel are column x, bits 2-3
; column x + 256, told apart by the palette. Letters are OR-ed in, 3 (white) beats 1 (black).
render:
    addiu sp, sp, -0x38
    sw    ra, 0x34(sp)
    sw    s0, 0x10(sp)
    sw    s1, 0x14(sp)
    sw    s2, 0x18(sp)
    sw    s3, 0x1C(sp)
    sw    s4, 0x20(sp)
    sw    s5, 0x24(sp)
    sw    s6, 0x28(sp)
    sw    s7, 0x2C(sp)
    lhu   t0, 4(a0)
    li    t1, TEXBUF
    addu  s0, a0, t0             ; s0 text
    li    t2, TEXBUF + 2 * LINE_ROWS * 128
@@clear:
    addiu t1, t1, 4
    bne   t1, t2, @@clear
    sw    zero, -4(t1)
    li    t3, palettes
    addiu t4, t3, 64
@@palette:
    lw    t5, 0(t3)
    addiu t3, t3, 4
    sw    t5, 0(t1)
    bne   t3, t4, @@palette
    addiu t1, t1, 4

    li    s1, TEXBUF             ; s1 texture rows of this line
    li    s2, packet_lines       ; s2 its two sprites
    sh    zero, 0x10(s2)         ; no second line: width 0
    sh    zero, 0x24(s2)
    sh    zero, 0x38(s2)
    sh    zero, 0x4C(s2)
    li    s3, advances - 0x20
    li    s4, glyphs - 0x20 * 120
    li    t6, 10
    move  t0, s0
    addiu a1, a1, -LINE_ROWS     ; a1 top of this line on screen: one line higher if there are two
@@count:
    lbu   t1, 0(t0)
    addiu t0, t0, 1
    beqz  t1, @@line
    nop
    bne   t1, t6, @@count
    nop
    addiu a1, a1, -LINE_ROWS

@@line:
    move  s5, zero               ; s5 pen x
@@char:
    lbu   t0, 0(s0)
    li    t6, 10
    beqz  t0, @@line_end
    addiu s0, s0, 1
    beq   t0, t6, @@line_end
    addu  t1, s3, t0
    lbu   s6, 0(t1)              ; advance
    sll   t1, t0, 7              ; x 120 = x128 - x8
    sll   t2, t0, 3
    subu  t1, t1, t2
    addu  s7, s4, t1             ; glyph rows
    srl   t0, s5, 3              ; word column
    andi  t1, s5, 7
    sll   t1, t1, 2              ; shift in the word
    li    t2, 31
    subu  t2, t2, t1
    andi  t3, t0, 31             ; three words: address and which half of the line each is in
    sll   t3, t3, 2
    addu  t3, s1, t3
    srl   t4, t0, 5
    sll   t4, t4, 1
    addiu t0, t0, 1
    andi  t5, t0, 31
    sll   t5, t5, 2
    addu  t5, s1, t5
    srl   t6, t0, 5
    sll   t6, t6, 1
    addiu t0, t0, 1
    andi  t7, t0, 31
    sll   t7, t7, 2
    addu  t7, s1, t7
    srl   t8, t0, 5
    sll   t8, t8, 1
    li    t9, LINE_ROWS
@@row:
    lw    v0, 0(s7)
    lw    v1, 4(s7)
    addiu s7, s7, 8
    or    a2, v0, v1
    beqz  a2, @@blank
    addiu t9, t9, -1
    sllv  a2, v0, t1
    sllv  a2, a2, t4
    lw    a3, 0(t3)
    srl   v0, v0, 1
    or    a3, a3, a2
    sw    a3, 0(t3)
    srlv  v0, v0, t2
    sllv  a2, v1, t1
    or    a2, a2, v0
    sllv  a2, a2, t6
    lw    a3, 0(t5)
    srl   v1, v1, 1
    or    a3, a3, a2
    sw    a3, 0(t5)
    srlv  v1, v1, t2
    sllv  v1, v1, t8
    lw    a3, 0(t7)
    nop
    or    a3, a3, v1
    sw    a3, 0(t7)
@@blank:
    addiu t3, t3, 128
    addiu t5, t5, 128
    bnez  t9, @@row
    addiu t7, t7, 128
    b     @@char
    addu  s5, s5, s6

@@line_end:                      ; t0 = 0 or 10
    addiu s5, s5, 2              ; outline and shadow after the last letter
    li    t1, 320
    subu  t1, t1, s5
    sra   t1, t1, 1              ; centred
    sh    t1, 0x08(s2)
    sh    a1, 0x0A(s2)
    addiu t1, t1, 256
    sh    t1, 0x1C(s2)
    sh    a1, 0x1E(s2)
    slti  t2, s5, 257
    bnez  t2, @@short
    move  t3, zero
    addiu t3, s5, -256
    li    s5, 256
@@short:
    sh    s5, 0x10(s2)
    sh    t3, 0x24(s2)
    addiu a1, a1, LINE_ROWS
    addiu s1, s1, LINE_ROWS * 128
    bnez  t0, @@line
    addiu s2, s2, 0x28

    li    a0, texture_rect
    li    a1, TEXBUF
    jal   LoadImage
    nop
    lw    ra, 0x34(sp)
    lw    s0, 0x10(sp)
    lw    s1, 0x14(sp)
    lw    s2, 0x18(sp)
    lw    s3, 0x1C(sp)
    lw    s4, 0x20(sp)
    lw    s5, 0x24(sp)
    lw    s6, 0x28(sp)
    lw    s7, 0x2C(sp)
    jr    ra
    addiu sp, sp, 0x38

; ---------------------------------------------------------------- data
.align 4
texture_rect: .halfword 256, 480, 64, 31     ; never used by the game (docs/re/subtitles.md)
palettes:                       ; clear, black, -, white by bits 0-1; then by bits 2-3
    .halfword 0, 0x8000, 0x8000, 0x7FFF,  0, 0x8000, 0x8000, 0x7FFF
    .halfword 0, 0x8000, 0x8000, 0x7FFF,  0, 0x8000, 0x8000, 0x7FFF
    .halfword 0, 0, 0, 0,  0x8000, 0x8000, 0x8000, 0x8000
    .halfword 0x8000, 0x8000, 0x8000, 0x8000,  0x7FFF, 0x7FFF, 0x7FFF, 0x7FFF

.align 4
advances:    .incbin ADVANCES_BIN
.align 4
glyphs:      .incbin GLYPHS_BIN
.align 4
resident:    .incbin RESIDENT_BIN ; menu clips and films
.align 4
payload_end:
.if payload_end > TEXBUF
    .error "the resident subtitles run into TEXBUF"
.endif
.close
