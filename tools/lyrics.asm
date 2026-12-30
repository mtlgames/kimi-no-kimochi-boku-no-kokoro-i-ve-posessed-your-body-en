; The English lyrics over the opening movie (docs/re/graphics.md, "Opening FMV"). Assembled by tools/lyrics.py.
;
; The player (0x800600B8) decodes a 320x240 24-bit frame in twenty 16 px strips and LoadImages each one from its
; slice callback. hook_in notes which frame goes into the decoder; hook_load edits each strip of that frame in RAM
; before it is uploaded: the band of the Japanese caption is blended from the rows above and below it, then the English
; line is drawn. R3000: a loaded value is not there until the instruction after the next one.
.psx

DECDCTIN    equ 0x80087DDC
LOADIMAGE   equ 0x800896F0
FRAMENUMBER equ 0x80114180      ; number of the frame last taken from the disc, counted from 1
STUB_AT     equ 0x80043A5C      ; unused compressor, after the memory card title (docs/re/exe.md)
ENTRY       equ 0x800137F0

STRIDE      equ 48              ; bytes in a strip row: 16 pixels of 3
TOP         equ 200             ; the row above the band; the text box starts here
BAND        equ 201
BANDROWS    equ 28
BOTTOM      equ 229             ; the row below the band
BOXROWS     equ 30
BOXCOLS     equ 18              ; strips 1..18 hold the box, x 16..303
BMPROW      equ 144             ; 288 pixels at 4 bits
BMP         equ BMPROW * BOXROWS

; ---- startup: move the blob out of the way of the BSS clear ----
.open EXEFILE, 0x8000F800
.org STUB_AT
.area 0x40
stub:
    li      t0, LOADED_AT
    li      t1, RUN_AT
    li      t2, LOADED_AT + BLOBSIZE
@@copy:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    sw      t3, 0(t1)
    bne     t0, t2, @@copy
    addiu   t1, t1, 4
    j       ENTRY
    nop
.endarea

.org 0x80060684
    jal     hook_in
.org 0x80060C78
    jal     hook_load
.close

; ---- the blob ----
.create BLOBFILE, RUN_AT
data:
    .incbin DATAFILE            ; 16 x (first, last) frames; 16 colours; 16 weights of the picture; the bitmaps
lines       equ data
colours     equ data + 64
weights     equ data + 80
bitmaps     equ data + 112

.align 4
frame:
    .word   0xFFFFFFFF

hook_in:                        ; a0, a1 are DecDCTin's
    lui     t0, hi(FRAMENUMBER)
    lw      t1, lo(FRAMENUMBER)(t0)
    lui     t0, hi(frame)
    addiu   t1, t1, -1          ; counted from 0, as in gfx/movies.tsv
    j       DECDCTIN
    sw      t1, lo(frame)(t0)

hook_load:                      ; a0 = RECT of the strip, a1 = its pixels. Called from the DMA callback.
    lui     t0, hi(frame)
    lw      t1, lo(frame)(t0)
    li      t2, lines
    li      t3, 0               ; line number
@@find:
    lhu     t4, 0(t2)
    lhu     t5, 2(t2)
    addiu   t2, t2, 4
    sltu    at, t1, t4
    bnez    at, @@next
    sltu    at, t5, t1
    beqz    at, @@found
    nop
@@next:
    addiu   t3, t3, 1
    slti    at, t3, NLINES
    bnez    at, @@find
    nop
@@done:
    j       LOADIMAGE
    nop

@@found:
    lhu     t4, 4(a0)           ; width: 24 halfwords for a 24-bit strip
    lhu     t6, 0(a0)           ; x in halfwords: 24 per strip
    li      at, 24
    bne     t4, at, @@done
    li      at, 2731            ; x / 24 == x * 2731 >> 16 for the twenty strips
    multu   t6, at

    ; cover: each byte column of the band runs from the row above to the row below
    addiu   t0, a1, TOP * STRIDE
    addiu   t2, a1, TOP * STRIDE + STRIDE
    mflo    t6
    srl     t6, t6, 16          ; t6 = strip number
@@column:
    lbu     t4, 0(t0)
    lbu     t5, (BOTTOM - TOP) * STRIDE(t0)
    li      at, 2260            ; 65536 / 29
    subu    t5, t5, t4
    mult    t5, at
    sll     t4, t4, 8
    addiu   t4, t4, 0x80        ; t4 = value, 8 fraction bits
    addiu   t7, t0, STRIDE
    li      t8, BANDROWS
    mflo    t5
    sra     t5, t5, 8           ; t5 = step per row
@@row:
    addu    t4, t4, t5
    srl     at, t4, 8
    sb      at, 0(t7)
    addiu   t8, t8, -1
    bnez    t8, @@row
    addiu   t7, t7, STRIDE
    addiu   t0, t0, 1
    bne     t0, t2, @@column
    nop

    ; text: strips 1..18, eight bitmap bytes to a row
    addiu   t6, t6, -1
    sltiu   at, t6, BOXCOLS
    beqz    at, @@done
    li      at, BMP
    multu   t3, at
    sll     t6, t6, 3
    li      t0, bitmaps
    addu    t0, t0, t6
    addiu   t2, a1, TOP * STRIDE    ; t2 = pixel
    li      t9, BOXROWS
    mflo    t5
    addu    t0, t0, t5          ; t0 = bitmap
@@line:
    li      t8, 8
@@byte:
    lbu     t4, 0(t0)
    li      t7, 2               ; two pixels, the left one in the low nibble
@@pixel:
    andi    t5, t4, 15
    beqz    t5, @@skip
    li      v0, colours
    addu    v0, v0, t5
    lbu     t3, 0(v0)           ; t3 = colour, already weighted
    sll     t5, t5, 1
    li      v0, weights
    addu    v0, v0, t5
    lhu     t5, 0(v0)           ; t5 = weight of the picture, /256
    li      v1, 3
@@channel:
    lbu     v0, 0(t2)
    addiu   v1, v1, -1
    multu   v0, t5
    mflo    v0
    srl     v0, v0, 8
    addu    v0, v0, t3
    sb      v0, 0(t2)
    bnez    v1, @@channel
    addiu   t2, t2, 1
    b       @@nibble
    nop
@@skip:
    addiu   t2, t2, 3
@@nibble:
    addiu   t7, t7, -1
    bnez    t7, @@pixel
    srl     t4, t4, 4
    addiu   t8, t8, -1
    bnez    t8, @@byte
    addiu   t0, t0, 1
    addiu   t0, t0, BMPROW - 8
    addiu   t9, t9, -1
    bnez    t9, @@line
    nop
    j       LOADIMAGE
    nop
.close
