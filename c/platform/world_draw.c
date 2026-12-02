#include "world_draw.h"
#include "world_graphics.h"
#include "jsp.h"

static struct jsp_sprite_s sprites[WORLD_COUNT];
static struct jsp_rect viewport = { 0, 0, 32, 24 };
static uint16_t visible_mask;

void world_draw_init(void) {
    uint8_t i;
    for (i = 0; i < WORLD_COUNT; ++i) {
        sprites[i].rows = world_poses[i].rows;
        sprites[i].cols = world_poses[i].cols;
        sprites[i].pixels = (uint8_t *)world_poses[i].pixels;
        sprites[i].clip = &viewport;
        jsp_init_sprite(&sprites[i]);
    }
}

static void show_mask(uint16_t wanted) {
    uint8_t i;
    for (i = 0; i < WORLD_COUNT; ++i) {
        uint16_t bit = (uint16_t)1 << i;
        if ((wanted ^ visible_mask) & bit) {
            if (wanted & bit) jsp_draw_sprite_mask2(&sprites[i], world_poses[i].x, world_poses[i].y);
            else jsp_sprite_park(&sprites[i]);
        }
    }
    visible_mask = wanted;
}

void world_hide(void) { show_mask(0); }

void world_draw(const Game *game) {
    uint16_t mask = (uint16_t)1 << WORLD_HERO_FACES_GAMEA;
    mask |= (uint16_t)1 << (game->locks ? WORLD_PRINCESS_POSITIONS_POS1 : WORLD_PRINCESS_POSITIONS_POS2);
    if (game->locks >= 4) mask |= (uint16_t)1 << WORLD_PRINCESS_LOCKS_LOCK1;
    if (game->locks >= 3) mask |= (uint16_t)1 << WORLD_PRINCESS_LOCKS_LOCK3;
    if (game->locks >= 2) mask |= (uint16_t)1 << WORLD_PRINCESS_LOCKS_LOCK2;
    if (game->locks >= 1) mask |= (uint16_t)1 << WORLD_PRINCESS_LOCKS_LOCK4;
    if (game->hero.lives >= 1) mask |= (uint16_t)1 << WORLD_HERO_FACES_FACE1;
    if (game->hero.lives >= 2) mask |= (uint16_t)1 << WORLD_HERO_FACES_FACE2;
    if (game->hero.lives >= 3) mask |= (uint16_t)1 << WORLD_HERO_FACES_FACE3;
    show_mask(mask);
}
