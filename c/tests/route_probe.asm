SECTION code_user
PUBLIC _route_setup
PUBLIC _route_iy
PUBLIC _route_iff
PUBLIC _route_done

_route_setup:
    di
    ld iy,0x5c3a
    im 1
    ld a,(0x5b00)
    or a
    ret z
    ei
    ret

_route_iy:
    push iy
    pop hl
    ret

_route_iff:
    ld a,i
    ld l,0
    ret po
    inc l
    ret

_route_done:
    ret
