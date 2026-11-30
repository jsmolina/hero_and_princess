#include "player_draw.h"
#include "player_graphics.h"
#include "jsp.h"

void unpack(void *source, void *destination) __smallc __z88dk_callee;
__at(0x7800) uint8_t hero_pixels[HERO_PIXEL_BYTES];
__at(0x7800 + HERO_PIXEL_BYTES) uint8_t item_pixels[ITEM_PIXEL_BYTES];
static struct jsp_sprite_s body, item;
static struct jsp_rect viewport = { 0, 0, 32, 24 };
static uint8_t last_body = HERO_NO_STATE, last_item = HERO_NO_POSE;

void player_draw_init(void) {
    jsp_init_sprite(&body);
    jsp_init_sprite(&item);
    body.clip = item.clip = &viewport;
}

void player_hide(void) {
    jsp_sprite_park(&body);
    jsp_sprite_park(&item);
    last_body = last_item = HERO_NO_STATE;
}

static void draw_pose(struct jsp_sprite_s *sprite, uint8_t *pixels, const PackedPose *pose) {
    jsp_sprite_park(sprite);
    unpack((void *)pose->packed, pixels);
    sprite->rows = pose->rows;
    sprite->cols = pose->cols;
    sprite->pixels = pixels + 16;
    jsp_draw_sprite_mask2(sprite, pose->x, pose->y);
}

void player_draw(const Hero *hero) {
    uint8_t wanted_body = hero->visible ? hero->state : HERO_NO_STATE;
    uint8_t wanted_item = hero->visible ? hero->item_pose : HERO_NO_POSE;
    if (wanted_body != last_body) {
        if (wanted_body == HERO_NO_STATE) jsp_sprite_park(&body);
        else draw_pose(&body, hero_pixels, &player_poses[wanted_body]);
        last_body = wanted_body;
    }
    if (wanted_item != last_item) {
        if (wanted_item == HERO_NO_POSE) jsp_sprite_park(&item);
        else draw_pose(&item, item_pixels, &item_poses[wanted_item]);
        last_item = wanted_item;
    }
}
