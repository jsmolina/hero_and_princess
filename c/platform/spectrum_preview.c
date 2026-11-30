#include "preview_platform.h"
#include "graphics.h"
#include "jsp.h"
#include "statics.h"
#include <input.h>
#include <intrinsic.h>
#include <spectrum.h>

void unpack(void *source, void *destination) __smallc __z88dk_callee;

static uint8_t previous_advance;
static uint8_t previous_restart;
static uint8_t previous_sound_keys;

void platform_init(void) {
    zx_border(INK_BLACK);
    unpack((void *)background_cells_zx7, background_cells);
    jsp_init(0, PAPER_WHITE | INK_BLACK | BRIGHT);
    statics_init();
}

void platform_wait_frame(void) {
    intrinsic_halt();
}

Input platform_read_input(void) {
    Input input;
    uint8_t advance = in_KeyPressed(IN_KEY_SCANCODE_SPACE) != 0;
    uint8_t restart = in_KeyPressed(IN_KEY_SCANCODE_r) != 0;
    uint8_t sound_keys = (in_KeyPressed(IN_KEY_SCANCODE_1) ? 1 : 0)
        | (in_KeyPressed(IN_KEY_SCANCODE_2) ? 2 : 0)
        | (in_KeyPressed(IN_KEY_SCANCODE_3) ? 4 : 0)
        | (in_KeyPressed(IN_KEY_SCANCODE_4) ? 8 : 0);
    uint8_t pressed = sound_keys & ~previous_sound_keys;

    input.advance = advance && !previous_advance;
    input.restart = restart && !previous_restart;
    input.sound = (pressed & 1) ? SOUND_KEY_PRESS : (pressed & 2) ? SOUND_TAKE_KEY
        : (pressed & 4) ? SOUND_TAKE_SWORD : (pressed & 8) ? SOUND_DEATH : SOUND_NONE;
    previous_advance = advance;
    previous_restart = restart;
    previous_sound_keys = sound_keys;
    return input;
}

static void draw_background(void) {
    uint8_t row;
    uint8_t col;
    const uint8_t *pixels = background_cells;
    for (row = 0; row < 24; ++row) {
        for (col = 0; col < 32; ++col) {
            jsp_draw_background_tile(row, col, (uint8_t *)pixels);
            pixels += 8;
        }
    }
}

/* Called through the same interrupt-safe boundary as the playable build. */
void platform_draw_core(PreviewPage page) {
    if (page == PAGE_LOADING || page == PAGE_ALL_SEGMENTS) {
        statics_hide();
        zx_border(page == PAGE_LOADING ? INK_BLACK : INK_WHITE);
        unpack((void *)(page == PAGE_LOADING ? loading_screen_zx7 : all_segments_zx7), (void *)0x4000);
    } else {
        zx_border(INK_WHITE);
        draw_background();
        if (page == PAGE_STATICS) {
            statics_show();
        } else {
            statics_hide();
        }
        jsp_redraw();
    }
}
