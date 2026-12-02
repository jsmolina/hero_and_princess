; Union all LCD segments directly into video RAM using existing MASK2 artwork.
; Called only inside the interrupt-safe drawing boundary. No sprite registry
; entries or extra frame buffers are needed for the 104-position reset view.
SECTION code_user
PUBLIC _reset_stamp
EXTERN _reset_ink

; HL = StaticPose { pixels(w), x, y, rows, cols }. Preserve the C frame pointer.
_reset_stamp:
    push ix
    push hl
    pop ix
    ld a,(ix+3)
    cp 192
    jp nc,stamp_done
    ld (stamp_y),a
    ld e,(ix+0)
    ld d,(ix+1)
    ld (stamp_source),de
    ld a,(ix+2)
    and 7
    ld (stamp_shift),a
    ld a,(ix+2)
    srl a
    srl a
    srl a
    ld (stamp_col),a
    ld a,(ix+5)
    ld (stamp_cols),a
    ld a,(ix+4)
    add a,a
    add a,a
    add a,a
    ld c,a
    add a,8
    ld l,a
    ld h,0
    add hl,hl
    ld (stamp_stride),hl
    ld a,192
    sub (ix+3)
    cp c
    jr c,stamp_height
    ld a,c
stamp_height:
    ld (stamp_height_left),a

stamp_column:
    ld a,(stamp_col)
    cp 32
    jp nc,stamp_done
    ; Spectrum bitmap address for the first row of this byte-column.
    ld a,(stamp_y)
    and 7
    or 0x40
    ld h,a
    ld a,(stamp_y)
    and 0xc0
    rrca
    rrca
    rrca
    or h
    ld h,a
    ld a,(stamp_y)
    and 0x38
    add a,a
    add a,a
    ld l,a
    ld a,(stamp_col)
    or l
    ld l,a
    ld de,(stamp_source)
    ld a,(stamp_height_left)
    ld (stamp_rows),a

stamp_row:
    ld a,(_reset_ink)
    or a
    jr nz,stamp_graph
    ld a,(de)
    cpl                              ; Opaque bits to clear from the backdrop.
    jr stamp_value
stamp_graph:
    inc de
    ld a,(de)
    dec de
stamp_value:
    inc de
    inc de
    ld c,a
    ld b,0
    ld a,(stamp_shift)
    or a
    jr z,stamp_left
stamp_rotate:
    srl c
    rr b
    dec a
    jr nz,stamp_rotate
stamp_left:
    ld a,(_reset_ink)
    or a
    ld a,c
    jr nz,stamp_left_ink
    cpl
    and (hl)
    jr stamp_left_write
stamp_left_ink:
    or (hl)
stamp_left_write:
    ld (hl),a
    ld a,(stamp_shift)
    or a
    jr z,stamp_next_row
    ld a,(stamp_col)
    cp 31
    jr nc,stamp_next_row
    inc hl
    ld a,(_reset_ink)
    or a
    ld a,b
    jr nz,stamp_right_ink
    cpl
    and (hl)
    jr stamp_right_write
stamp_right_ink:
    or (hl)
stamp_right_write:
    ld (hl),a
    dec hl
stamp_next_row:
    ; Next scanline in the Spectrum's interleaved bitmap.
    inc h
    ld a,h
    and 7
    jr nz,stamp_row_ready
    ld a,l
    add a,32
    ld l,a
    jr c,stamp_row_ready
    ld a,h
    sub 8
    ld h,a
stamp_row_ready:
    ld a,(stamp_rows)
    dec a
    ld (stamp_rows),a
    jp nz,stamp_row
    ld hl,(stamp_source)
    ld de,(stamp_stride)
    add hl,de
    ld (stamp_source),hl
    ld a,(stamp_col)
    inc a
    ld (stamp_col),a
    ld a,(stamp_cols)
    dec a
    ld (stamp_cols),a
    jp nz,stamp_column
stamp_done:
    pop ix
    ret

SECTION bss_compiler
stamp_source:      defs 2
stamp_stride:      defs 2
stamp_y:           defs 1
stamp_shift:       defs 1
stamp_col:         defs 1
stamp_cols:        defs 1
stamp_height_left: defs 1
stamp_rows:        defs 1
