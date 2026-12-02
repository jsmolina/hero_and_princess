#ifndef HP_ENEMIES_H
#define HP_ENEMIES_H
#include "hero.h"
#include "enemy_ids.h"

typedef struct { uint8_t body, arm, drop, choices, count; } MonkeyNode;
typedef struct { uint8_t next, victim; } BirdNode;
typedef struct { uint8_t next_left, next_right, victim; } BallNode;
extern const MonkeyNode patrol_nodes[], fight_nodes[];
extern const uint8_t patrol_choices[], fight_choices[];
extern const BirdNode bird_nodes[BIRD_COUNT];
extern const BallNode ball_nodes[BALL_COUNT];

typedef struct {
    uint8_t bird, monkey, arm, balls[2];
    uint8_t node, floor, hits, stun_ticks, paused;
    uint16_t random, normal_ms, fast_ms;
} Enemies;
enum { ENEMY_NO_HIT, ENEMY_KILL, ENEMY_PUSH };
typedef struct { uint8_t changed, hit; } EnemyEffects;

void enemies_start(Enemies *enemies);
void enemies_change_floor(Enemies *enemies, uint8_t floor);
void enemies_obstacles(const Enemies *enemies, HeroObstacles *obstacles);
void enemies_sword_hit(Enemies *enemies);
void enemies_update(Enemies *enemies, uint8_t hero_state, uint16_t elapsed_ms, EnemyEffects *effects);
#endif
