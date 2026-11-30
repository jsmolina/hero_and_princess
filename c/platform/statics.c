#include "statics.h"
#include "statics_graphics.h"
#include "graphics.h"
#include "jsp.h"

static struct jsp_sprite_s sprites[STATIC_COUNT];
static uint8_t upper_platform_cells[32][8];
static uint16_t visible_mask;

static void draw_upper_platform(void) {
    uint8_t col, row;
    const uint8_t *background = &background_cells[UPPER_PLATFORM_ROW * 32 * 8];
    for (col = 0; col < 32; ++col) {
        for (row = 0; row < 8; ++row) {
            upper_platform_cells[col][row] = *background++ | upper_platform_ink[row];
        }
        jsp_draw_background_tile(UPPER_PLATFORM_ROW, col, upper_platform_cells[col]);
    }
}

void statics_init(void) {
    uint8_t i;
    for (i = 0; i < STATIC_COUNT; ++i) {
        sprites[i].rows = static_poses[i].rows;
        sprites[i].cols = static_poses[i].cols;
        sprites[i].pixels = (uint8_t *)static_poses[i].pixels;
        jsp_init_sprite(&sprites[i]);
    }
}

static void show_mask(uint16_t wanted) {
    uint8_t i;
    if (!visible_mask && wanted) draw_upper_platform();
    for (i = 0; i < STATIC_COUNT; ++i) {
        uint16_t bit = (uint16_t)1 << i;
        if ((wanted ^ visible_mask) & bit) {
            if (wanted & bit) jsp_draw_sprite_mask2(&sprites[i], static_poses[i].x, static_poses[i].y);
            else jsp_sprite_park(&sprites[i]);
        }
    }
    visible_mask = wanted;
}

void statics_show(void) {
    show_mask(0x1ff);
}

void statics_hide(void) {
    show_mask(0);
}

void statics_draw_hero(const Hero *hero, uint8_t platform_phase) {
    uint16_t mask = 0x1ff;
    if (hero->has_key) mask &= ~((uint16_t)1 << STATIC_KEY);
    if (hero->has_sword) mask &= ~((uint16_t)1 << STATIC_SWORD);
    if (platform_phase) {
        mask &= ~((uint16_t)1 << STATIC_PLATFORM_PHASE_1);
        mask |= (uint16_t)1 << STATIC_PLATFORM_PHASE_2;
    }
    if (hero->support_visible) {
        mask &= ~((uint16_t)1 << STATIC_FRIEND_PLATFORM_REST);
        mask |= (uint16_t)1 << STATIC_FRIEND_PLATFORM_EXTENDED;
    }
    if (hero->opening_ticks) mask |= (uint16_t)1 << STATIC_KEY_ON_LOCK;
    show_mask(mask);
}
