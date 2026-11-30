#include "reset_draw.h"
#include "player_graphics.h"
#include "enemy_graphics.h"
#include "world_graphics.h"
#include "statics_graphics.h"

void unpack(void *source, void *destination) __smallc __z88dk_callee;
void reset_stamp(const StaticPose *pose) __z88dk_fastcall;
extern uint8_t hero_pixels[];
uint8_t reset_ink;

typedef struct { const PackedPose *poses; uint8_t count; } PoseGroup;
static const PoseGroup groups[] = {
    { player_poses, HERO_STATE_COUNT }, { item_poses, SWORD_POSE_COUNT },
    { bird_poses, BIRD_COUNT }, { monkey_poses, MONKEY_COUNT },
    { arm_poses, ARM_COUNT }, { ball_poses, BALL_COUNT }
};

void reset_draw(void) {
    uint8_t pass, group, i;
    StaticPose pose;
    /* Clear every silhouette first, then union every ink layer. A later
       pose must not erase another segment's ink with its white paper. */
    for (pass = 0; pass < 2; ++pass) {
        reset_ink = pass;
        for (i = 0; i < STATIC_COUNT; ++i) reset_stamp(&static_poses[i]);
        for (i = 0; i < WORLD_COUNT; ++i) reset_stamp(&world_poses[i]);
        for (group = 0; group < sizeof(groups) / sizeof(groups[0]); ++group) {
            const PackedPose *packed = groups[group].poses;
            for (i = 0; i < groups[group].count; ++i, ++packed) {
                unpack((void *)packed->packed, hero_pixels);
                pose.pixels = hero_pixels + 16;
                pose.x = packed->x;
                pose.y = packed->y;
                pose.rows = packed->rows;
                pose.cols = packed->cols;
                reset_stamp(&pose);
            }
        }
    }
}
