#include "platform.h"
#include "graphics.h"
#include "jsp.h"
#include "statics.h"
#include "player_draw.h"
#include "world_draw.h"
#include "enemy_draw.h"
#include "scene.h"
#include "reset_draw.h"
#include <intrinsic.h>
#include <spectrum.h>

void unpack(void *source, void *destination) __smallc __z88dk_callee;
static uint8_t previous_frame, last_mode = 255;

void platform_init(void) {
    zx_border(INK_WHITE);
    /* The playable TAP preloads the background cells at 0x6000. */
    jsp_init(0, PAPER_WHITE | INK_BLACK | BRIGHT);
    statics_init();
    world_draw_init();
    player_draw_init();
    enemy_draw_init();
    previous_frame = *(volatile uint8_t *)23672;
}

uint16_t platform_wait_frame(void) {
    uint8_t now, frames;
    do { intrinsic_halt(); now = *(volatile uint8_t *)23672; } while (now == previous_frame);
    frames = now - previous_frame;
    previous_frame = now;
    if (frames > 5) frames = 5;
    return (uint16_t)frames * 20;
}

static void text(uint8_t row, uint8_t col, const char *message) {
    scene_text(row, col, message);
}

static void hide_actors(void) {
    statics_hide();
    world_hide();
    player_hide();
    enemy_hide();
}

static void draw_background(void) {
    uint8_t row, col;
    const uint8_t *pixels = background_cells;
    for (row = 0; row < 24; ++row) {
        for (col = 0; col < 32; ++col) {
            jsp_draw_background_tile(row, col, (uint8_t *)pixels);
            pixels += 8;
        }
    }
}

/* Called through spectrum_guard.asm, which protects the ROM interrupt state. */
void platform_draw_core(const Game *game) {
    if (game->mode == GAME_MENU) {
        hide_actors();
        scene_clear();
        text(4, 7, "HERO AND PRINCESS");
        text(6, 14, "v0.1");
        text(8, 8, "1. Keyboard");
        text(10, 8, "2. Kempston");
        text(12, 8, "3. Sinclair");
        text(22, 5, "R RESET        M MENU");
    } else if (game->mode == GAME_RESET) {
        hide_actors();
        draw_background();
        statics_show();
        statics_hide();
        jsp_redraw();
        reset_draw();
    } else {
        if (last_mode != game->mode) {
            hide_actors();
            draw_background();
        }
        statics_draw_hero(&game->hero, game->platform_phase);
        world_draw(game);
        enemy_draw(&game->enemies);
        player_draw(&game->hero);
        if (game->mode == GAME_OVER) {
            text(10, 11, "GAME OVER");
        }
    }
    jsp_redraw();
    last_mode = game->mode;
}
