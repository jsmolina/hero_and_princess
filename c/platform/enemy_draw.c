#include "enemy_draw.h"
#include "enemy_graphics.h"
#include "jsp.h"

void unpack(void *source, void *destination) __smallc __z88dk_callee;
static uint8_t bird_pixels[BIRD_PIXEL_BYTES], monkey_pixels[MONKEY_PIXEL_BYTES];
static uint8_t arm_pixels[ARM_PIXEL_BYTES], left_pixels[BALL_PIXEL_BYTES], middle_pixels[BALL_PIXEL_BYTES];
static struct jsp_sprite_s actors[5];
static struct jsp_rect viewport = { 0, 0, 32, 24 };
static uint8_t previous[5] = { 255, 255, 255, 255, 255 };
typedef struct { const PackedPose *poses; uint8_t *pixels; } Channel;
static const Channel channels[5] = {
    { bird_poses, bird_pixels }, { monkey_poses, monkey_pixels }, { arm_poses, arm_pixels },
    { ball_poses, left_pixels }, { ball_poses, middle_pixels }
};

void enemy_draw_init(void) {
    uint8_t i;
    for (i = 0; i < 5; ++i) {
        jsp_init_sprite(&actors[i]);
        actors[i].clip = &viewport;
    }
}

void enemy_hide(void) {
    uint8_t i;
    for (i = 0; i < 5; ++i) {
        jsp_sprite_park(&actors[i]);
        previous[i] = ENEMY_NONE;
    }
}

void enemy_draw(const Enemies *enemies) {
    uint8_t i;
    uint8_t wanted[5] = { enemies->bird, enemies->monkey, enemies->arm,
                         enemies->balls[0], enemies->balls[1] };
    for (i = 0; i < 5; ++i) {
        uint8_t id = wanted[i];
        if (id != previous[i]) {
            struct jsp_sprite_s *actor = &actors[i];
            jsp_sprite_park(actor);
            if (id != ENEMY_NONE) {
                const PackedPose *pose = &channels[i].poses[id];
                uint8_t *pixels = channels[i].pixels;
                unpack((void *)pose->packed, pixels);
                actor->rows = pose->rows;
                actor->cols = pose->cols;
                actor->pixels = pixels + 16;
                jsp_draw_sprite_mask2(actor, pose->x, pose->y);
            }
            previous[i] = id;
        }
    }
}
