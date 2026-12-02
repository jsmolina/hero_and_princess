#ifndef HP_HERO_H
#define HP_HERO_H

#include "controls.h"
#include "sound.h"
#include "hero_ids.h"

enum { HERO_RIGHT, HERO_LEFT, HERO_UP, HERO_DOWN, HERO_ACTION, HERO_ACTION_COUNT, HERO_IDLE = 255 };
enum { TRANSITION_NONE, TRANSITION_MOVE, TRANSITION_KEY, TRANSITION_SWORD, TRANSITION_FIGHT, TRANSITION_UNLOCK, TRANSITION_GUARDED };
enum { MONKEY_NONE, MONKEY_LEFT, MONKEY_MIDDLE, MONKEY_RIGHT };

typedef struct { uint8_t kind, target; } HeroTransition;
typedef struct { HeroTransition input[HERO_ACTION_COUNT]; uint8_t automatic, fatal; } HeroNode;
extern const HeroNode hero_nodes[HERO_STATE_COUNT];
extern const uint8_t hero_item_pose[HERO_STATE_COUNT];
extern const uint8_t sword_swing_next[SWORD_POSE_COUNT];

typedef struct {
    uint8_t state, item_pose, lives, has_key, has_sword;
    uint8_t dead, game_over, visible, opening_ticks, death_ticks;
    uint8_t support_visible, floor, previous_action, repeat_ticks, fast_ticks;
    uint16_t automatic_ticks, elapsed_remainder;
} Hero;

typedef struct {
    uint8_t changed, lock_opened, unlock_finished, sword_hit;
    SoundId sound;
} HeroEffects;

/* A snapshot of enemy obstacles, expressed in the hero's FSM states. */
typedef struct {
    uint8_t monkey, ball_victims[2];
} HeroObstacles;

void hero_start(Hero *hero);
void hero_retry(Hero *hero);
void hero_die(Hero *hero, HeroEffects *effects);
void hero_knock_back(Hero *hero, const HeroObstacles *obstacles, HeroEffects *effects);
void hero_update(Hero *hero, uint8_t buttons, uint16_t elapsed_ms, const HeroObstacles *obstacles, HeroEffects *effects);

#endif
