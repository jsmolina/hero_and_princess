; Spectrum ROM beeper: period = (3500000 / Hz - 236) / 8.
; Pattern playback occupies the CPU; no sample bytes are read or played.
SECTION code_user
PUBLIC _beeper_tone
PUBLIC _beeper_rest

; void beeper_tone(uint16_t period, uint16_t cycles) __smallc __z88dk_callee;
_beeper_tone:
    pop bc
    pop de
    pop hl
    push bc
    ld a,d
    or e
    ret z
    dec de                         ; ROM expects cycles minus one.
    ld a,i
    push af                        ; Preserve the caller's interrupt state.
    di
    push ix                        ; ROM BEEP uses IX for fine timing.
    call 0x03b5
    di                             ; ROM BEEP ends with EI; restore our saved state below.
    pop ix
    ld a,(0x5c48)                  ; Preserve the current border colour.
    rrca
    rrca
    rrca
    and 7
    or 8
    out (254),a                    ; Speaker low at the end of every note.
    pop af
    ret po
    ei
    ret

; void beeper_rest(uint16_t quarter_ms) __z88dk_fastcall;
_beeper_rest:
    ld a,h
    or l
    ret z
rest_tick:
    ld b,64
rest_delay:
    djnz rest_delay
    ld a,0                         ; Timing padding: 875 T states per tick.
    nop
    nop
    dec hl
    ld a,h
    or l
    jr nz,rest_tick
    ret
