; Bridge SDCC's C symbol to z88dk's standard ZX7 decompressor.
SECTION code_user
PUBLIC _unpack
EXTERN asm_dzx7_standard

; void unpack(void *source, void *destination) __smallc __z88dk_callee;
_unpack:
    pop hl
    pop de
    ex (sp),hl
    jp asm_dzx7_standard
