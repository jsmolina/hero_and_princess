; JSP uses IY for clipping and compositing. The Spectrum ROM's IM1 handler
; expects IY=0x5c3a, so no ROM interrupt may run while JSP owns that register.
; Keep this boundary around both sprite setup and redraw, not just jsp_redraw.
SECTION code_user
PUBLIC _platform_draw
EXTERN _platform_draw_core

; Both builds take one stack argument: a Game pointer or a PreviewPage enum.
; The original argument remains on the caller's stack (the normal C ABI).
_platform_draw:
    ld hl,2
    add hl,sp
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld a,i
    di
    push af                       ; IFF2 is in the parity flag.
    push iy
    push de                       ; Forward the argument below the saved state.
    call _platform_draw_core
    pop hl
    pop iy                        ; Restore the ROM register before interrupts.
    pop af
    ret po                        ; Preserve callers that entered with DI.
    ei
    ret
