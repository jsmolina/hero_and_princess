#include "scene.h"
#include "jsp.h"

/* Menus use ROM glyphs directly, avoiding a redundant 512-byte font table. */
void jsp_init_tile_table(void) {}

void scene_clear(void) {
    static const uint8_t blank[8] = { 0 };
    uint8_t row, col;
    for (row = 0; row < 24; ++row)
        for (col = 0; col < 32; ++col)
            jsp_draw_background_tile(row, col, (uint8_t *)blank);
}

void scene_text(uint8_t row, uint8_t col, const char *message) {
    while (*message && col < 32) {
        uint8_t ch = *message++;
        jsp_draw_background_tile(row, col++, (uint8_t *)(0x3c00 + (uint16_t)ch * 8));
    }
}
