#include "enemies.h"

static const MonkeyNode *monkey_node(const Enemies *enemies) {
    return enemies->floor == 3 ? &fight_nodes[enemies->node] : &patrol_nodes[enemies->node];
}

static void show_monkey(Enemies *enemies) {
    const MonkeyNode *node = monkey_node(enemies);
    enemies->monkey = node->body;
    enemies->arm = enemies->stun_ticks ? ENEMY_NONE : node->arm;
}

static uint8_t random_byte(Enemies *enemies) {
    enemies->random = (enemies->random >> 1) ^ ((enemies->random & 1) ? 0xb400 : 0);
    return (uint8_t)enemies->random;
}

void enemies_start(Enemies *enemies) {
    if (!enemies->random) enemies->random = 0xace1;
    enemies->bird = BIRD_POS1;
    enemies->balls[0] = enemies->balls[1] = ENEMY_NONE;
    enemies->floor = 1;
    enemies->node = PATROL_LEFT;
    enemies->hits = MONKEY_HITS;
    enemies->stun_ticks = enemies->paused = 0;
    enemies->normal_ms = enemies->fast_ms = 0;
    show_monkey(enemies);
}

void enemies_change_floor(Enemies *enemies, uint8_t floor) {
    uint8_t old_floor = enemies->floor;
    enemies->floor = floor;
    enemies->stun_ticks = 0;
    if (floor == 3 || old_floor == 3) {
        enemies->node = floor == 3 ? FIGHT_LEFT : PATROL_LEFT;
        enemies->hits = MONKEY_HITS;
        show_monkey(enemies);
    }
}

void enemies_obstacles(const Enemies *enemies, HeroObstacles *obstacles) {
    uint8_t i;
    obstacles->monkey = enemies->stun_ticks ? MONKEY_NONE : monkey_node(enemies)->body + MONKEY_LEFT;
    for (i = 0; i < 2; ++i) {
        uint8_t ball = enemies->balls[i];
        obstacles->ball_victims[i] = ball == ENEMY_NONE ? HERO_NO_STATE : ball_nodes[ball].victim;
    }
}

void enemies_sword_hit(Enemies *enemies) {
    uint8_t body;
    if (enemies->floor != 3 || enemies->stun_ticks) return;
    if (enemies->node == FIGHT_LEFTPUNCH2 || enemies->node == FIGHT_MIDDLEPUNCH2 || enemies->node == FIGHT_RIGHTPUNCH2) return;
    if (--enemies->hits) return;
    enemies->hits = MONKEY_HITS;
    body = monkey_node(enemies)->body;
    if (body == MONKEY_LEFT_ID) enemies->node = FIGHT_MIDDLE;
    else if (body == MONKEY_MIDDLE_ID) enemies->node = FIGHT_RIGHT;
    else enemies->stun_ticks = 32;
    show_monkey(enemies);
}

static uint8_t ball_victim(const Enemies *enemies, uint8_t hero) {
    uint8_t i;
    for (i = 0; i < 2; ++i) {
        uint8_t ball = enemies->balls[i];
        if (ball != ENEMY_NONE && ball_nodes[ball].victim == hero) return 1;
    }
    return 0;
}

static void move_monkey(Enemies *enemies, uint8_t hero, EnemyEffects *effects) {
    const MonkeyNode *old = monkey_node(enemies), *next;
    uint8_t choice = random_byte(enemies);
    if (enemies->stun_ticks) return;
    if (enemies->floor == 3) {
        /* Idle is 60%; the remaining choices share 40%. This also makes the
           JS right-hand punch entry reachable instead of ignoring choice 3. */
        choice = choice < 154 ? 0 : 1 + choice % (old->count - 1);
        enemies->node = fight_choices[old->choices + choice];
        if ((old->arm == ARM_LEFTPUNCH && hero == HERO_POS24)
            || (old->arm == ARM_MIDDLEPUNCH && hero == HERO_POS25)
            || (old->arm == ARM_RIGHTPUNCH && hero == HERO_POS26)) {
            enemies->hits = MONKEY_HITS;
            effects->hit = old->body == MONKEY_LEFT_ID ? ENEMY_KILL : ENEMY_PUSH;
        }
    } else {
        enemies->node = patrol_choices[old->choices + choice % old->count];
    }
    show_monkey(enemies);
    next = monkey_node(enemies);
    if (next->drop && enemies->floor != 3) {
        uint8_t slot = next->body == MONKEY_LEFT_ID ? 0 : 1;
        if (enemies->balls[slot] == ENEMY_NONE) {
            if (slot == 0) enemies->balls[slot] = enemies->floor == 1 ? BALL_HBTOPSCREENFALLSLEFT : BALL_HTTOPSCREENFALLSLEFT;
            else enemies->balls[slot] = enemies->floor == 1 ? BALL_HBTOPSCREENFALLSMIDDLE1 : BALL_HTTOPSCREENFALLSMIDDLE1;
        }
    }
}

static void normal_tick(Enemies *enemies, uint8_t hero, EnemyEffects *effects) {
    uint8_t i;
    uint8_t to_right = hero == HERO_POS17 || hero == HERO_POS18 || hero == HERO_POS19 || hero == HERO_POS20 || hero == HERO_POS21;
    if (bird_nodes[enemies->bird].victim == hero || ball_victim(enemies, hero)) {
        effects->hit = ENEMY_KILL;
        return;
    }
    enemies->bird = bird_nodes[enemies->bird].next;
    move_monkey(enemies, hero, effects);
    for (i = 0; i < 2; ++i) {
        uint8_t ball = enemies->balls[i];
        if (ball != ENEMY_NONE) enemies->balls[i] = to_right ? ball_nodes[ball].next_right : ball_nodes[ball].next_left;
    }
    effects->changed = 1;
}

void enemies_update(Enemies *enemies, uint8_t hero, uint16_t elapsed_ms, EnemyEffects *effects) {
    if (enemies->paused) return;
    enemies->fast_ms += elapsed_ms;
    while (enemies->fast_ms >= 250) {
        enemies->fast_ms -= 250;
        if (enemies->stun_ticks) {
            --enemies->stun_ticks;
            enemies->monkey = enemies->stun_ticks & 1 ? ENEMY_NONE : monkey_node(enemies)->body;
            effects->changed = 1;
            if (!enemies->stun_ticks) {
                enemies->node = FIGHT_RIGHT;
                show_monkey(enemies);
                if (hero == HERO_POS27) effects->hit = ENEMY_KILL;
            }
        }
    }
    enemies->normal_ms += elapsed_ms;
    while (enemies->normal_ms >= 1000 && !effects->hit) {
        enemies->normal_ms -= 1000;
        normal_tick(enemies, hero, effects);
    }
}
