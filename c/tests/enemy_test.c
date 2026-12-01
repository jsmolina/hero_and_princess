#include "game.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static EnemyEffects tick(Enemies *enemies, uint8_t hero, uint16_t ms) {
    EnemyEffects effects = { 0, 0 };
    enemies_update(enemies, hero, ms, &effects);
    return effects;
}

static void reset(Enemies *enemies) {
    memset(enemies, 0, sizeof(*enemies));
    enemies_start(enemies);
}

static uint8_t monkey_blocking(const Enemies *enemies) {
    HeroObstacles obstacles;
    enemies_obstacles(enemies, &obstacles);
    return obstacles.monkey;
}

static void test_bird_and_balls(void) {
    Enemies enemies;
    EnemyEffects effects;
    uint8_t i, before;
    reset(&enemies);
    for (i = 0; i < BIRD_COUNT; ++i) tick(&enemies, HERO_POS1, 1000);
    assert(enemies.bird == BIRD_POS1);
    enemies.bird = BIRD_POS2;
    effects = tick(&enemies, HERO_POS10, 1000);
    assert(effects.hit == ENEMY_KILL && enemies.bird == BIRD_POS2);
    enemies.bird = BIRD_POS3;
    assert(tick(&enemies, HERO_POS9, 1000).hit == ENEMY_KILL);
    enemies.bird = BIRD_POS4;
    assert(tick(&enemies, HERO_POS6, 1000).hit == ENEMY_KILL);
    reset(&enemies);
    enemies.balls[0] = BALL_HBDOWNSCREENMIDDLE;
    assert(tick(&enemies, HERO_POS4, 1000).hit == ENEMY_KILL);
    reset(&enemies);
    enemies.balls[1] = BALL_HBDOWNSCREENCLOSETOKEY;
    assert(tick(&enemies, HERO_POS2, 1000).hit == ENEMY_KILL);
    reset(&enemies);
    enemies.balls[0] = BALL_HTTOPSCREENRIGHT0;
    tick(&enemies, HERO_POS19, 1000);
    assert(enemies.balls[0] == BALL_HTTOPSCREENRIGHT1);
    reset(&enemies);
    enemies.balls[0] = BALL_HTTOPSCREENRIGHT0;
    tick(&enemies, HERO_POS24, 1000);
    assert(enemies.balls[0] == BALL_HTTOPSCREENLEFT1);
    reset(&enemies);
    enemies.balls[0] = BALL_HTTOPSCREENRIGHT3;
    tick(&enemies, HERO_POS1, 1000);
    assert(enemies.balls[0] == ENEMY_NONE);
    /* A throwing node advances its new ball on the same tick, like JS. */
    reset(&enemies);
    enemies.node = PATROL_LEFTTAKEDROP1;
    tick(&enemies, HERO_POS1, 1000);
    assert(enemies.balls[0] == BALL_HBTOPSCREENFALLSLEFTFLOOR);
    reset(&enemies);
    enemies_change_floor(&enemies, 2);
    enemies.node = PATROL_MIDDLETAKEDROP1;
    tick(&enemies, HERO_POS1, 1000);
    assert(enemies.balls[1] == BALL_HTTOPSCREENFALLSMIDDLE2);
    /* Existing throws occupy their slot; a new throw cannot overwrite one. */
    enemies.node = PATROL_MIDDLETAKEDROP1;
    before = enemies.balls[1];
    tick(&enemies, HERO_POS1, 1000);
    assert(enemies.balls[1] == ball_nodes[before].next_left);
}

static void test_monkey(void) {
    Enemies enemies;
    uint8_t stage, hit;
    reset(&enemies);
    enemies_change_floor(&enemies, 3);
    for (stage = MONKEY_LEFT; stage <= MONKEY_RIGHT; ++stage) {
        assert(monkey_blocking(&enemies) == stage);
        for (hit = 1; hit < MONKEY_HITS; ++hit) {
            enemies_sword_hit(&enemies);
            assert(monkey_blocking(&enemies) == stage);
        }
        enemies_sword_hit(&enemies);
    }
    assert(enemies.stun_ticks == 32 && monkey_blocking(&enemies) == MONKEY_NONE);
    assert(enemies.arm == ENEMY_NONE);
    tick(&enemies, HERO_POS27, 7750);
    assert(enemies.stun_ticks == 1);
    assert(tick(&enemies, HERO_POS27, 250).hit == ENEMY_KILL);
    assert(monkey_blocking(&enemies) == MONKEY_RIGHT);
    enemies_change_floor(&enemies, 2);
    assert(enemies.node == PATROL_LEFT && !enemies.stun_ticks);
    enemies_change_floor(&enemies, 3);
    enemies.node = FIGHT_LEFTPUNCH1;
    enemies.normal_ms = 0;
    assert(tick(&enemies, HERO_POS24, 1000).hit == ENEMY_NO_HIT);
    assert(enemies.arm == ARM_LEFTPUNCH);
    enemies_sword_hit(&enemies);
    assert(enemies.hits == MONKEY_HITS); /* Too late once the punch is out. */
    assert(tick(&enemies, HERO_POS24, 1000).hit == ENEMY_KILL);
    enemies.node = FIGHT_MIDDLEPUNCH2;
    assert(tick(&enemies, HERO_POS25, 1000).hit == ENEMY_PUSH);
    enemies.node = FIGHT_RIGHTPUNCH2;
    assert(tick(&enemies, HERO_POS26, 1000).hit == ENEMY_PUSH);
    enemies.paused = 1;
    stage = enemies.bird;
    tick(&enemies, HERO_POS1, 5000);
    assert(enemies.bird == stage);
    enemies_start(&enemies);
    assert(!enemies.paused && enemies.floor == 1 && enemies.balls[0] == ENEMY_NONE);
}

static void update(Game *game, uint8_t buttons, uint16_t ms) {
    GameInput input = { buttons, 0, 0, 0 };
    GameEffects effects;
    game_update(game, &input, ms, &effects);
}

static void press(Game *game, uint8_t button) {
    update(game, button, 20);
    update(game, 0, 20);
}

static void start(Game *game) {
    GameInput input = { 0, CONTROL_KEYBOARD, 0, 0 };
    GameEffects effects;
    game_init(game);
    game_update(game, &input, 20, &effects);
    update(game, 0, 20);
}

static void test_entering_ball_kills(void) {
    static const uint8_t states[] = { HERO_POS17, HERO_POS19, HERO_POS21, HERO_POS22 };
    static const uint8_t balls[] = { BALL_HTTOPSCREENRIGHT1, BALL_HTTOPSCREENRIGHT0,
                                    BALL_HTTOPSCREENLEFT1, BALL_HTTOPSCREENLEFT2 };
    Game game;
    GameEffects effects;
    GameInput left = { BUTTON_LEFT, 0, 0, 0 };
    uint8_t i, slot;
    for (slot = 0; slot < 2; ++slot) {
        for (i = 0; i < sizeof(states); ++i) {
            start(&game);
            game.hero.state = states[i];
            game.hero.floor = 2;
            enemies_change_floor(&game.enemies, 2);
            game.enemies.paused = 1;
            game.enemies.balls[slot] = balls[i];
            game_update(&game, &left, 20, &effects);
            assert(game.hero.state == hero_nodes[states[i]].input[HERO_LEFT].target);
            assert(game.hero.dead && game.hero.lives == 2 && effects.sound == SOUND_DEATH);
            update(&game, BUTTON_LEFT, 250);
            assert(game.hero.dead && game.hero.lives == 2); /* One life per collision. */
        }
    }
    /* A repeat must collide at the occupied pose before it can skip past it. */
    start(&game);
    game.hero.state = HERO_POS17;
    game.hero.floor = 2;
    enemies_change_floor(&game.enemies, 2);
    game.enemies.paused = 1;
    game.enemies.balls[1] = BALL_HTTOPSCREENRIGHT0;
    update(&game, BUTTON_LEFT, 250);
    assert(game.hero.state == HERO_POS21 && game.hero.dead && game.hero.lives == 2);

    /* Jump over the ball, then cross once it has passed underneath. */
    start(&game);
    game.hero.state = HERO_POS17;
    game.hero.floor = 2;
    game.hero.has_sword = 1;
    enemies_change_floor(&game.enemies, 2);
    game.enemies.paused = 1;
    game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT1;
    press(&game, BUTTON_ACTION);
    assert(game.hero.state == HERO_POS18 && game.hero.lives == 3);
    game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT2;
    press(&game, BUTTON_LEFT);
    assert(game.hero.state == HERO_POS19 && !game.hero.dead && game.hero.lives == 3);
    game.hero.state = HERO_POS17;
    game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT1;
    press(&game, BUTTON_RIGHT);
    assert(game.hero.state == HERO_POS16_1 && !game.hero.has_sword && !game.hero.dead);

    /* Entering an occupied pose from the other direction also kills. */
    start(&game);
    game.hero.state = HERO_POS21;
    game.hero.floor = 2;
    enemies_change_floor(&game.enemies, 2);
    game.enemies.paused = 1;
    game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT1;
    press(&game, BUTTON_RIGHT);
    assert(game.hero.state == HERO_POS19 && game.hero.dead && game.hero.lives == 2);

    /* Automatic landing must check the same collision immediately. */
    start(&game);
    game.hero.state = HERO_POS18;
    game.hero.floor = 2;
    game.hero.automatic_ticks = 80;
    game.hero.fast_ticks = 24;
    enemies_change_floor(&game.enemies, 2);
    game.enemies.paused = 1;
    game.enemies.balls[1] = BALL_HTTOPSCREENRIGHT2;
    update(&game, 0, 10);
    assert(game.hero.state == HERO_POS17 && game.hero.dead && game.hero.lives == 2);
}

static void test_game_integration(void) {
    Game game;
    uint8_t stage, hit;
    start(&game);
    game.hero.state = HERO_POS24;
    game.hero.floor = 3;
    game.hero.has_sword = game.hero.has_key = 1;
    game.hero.item_pose = SWORD_POS24;
    enemies_change_floor(&game.enemies, 3);
    for (stage = MONKEY_LEFT; stage <= MONKEY_RIGHT; ++stage) {
        press(&game, BUTTON_RIGHT);
        assert(game.hero.state == (stage == MONKEY_LEFT ? HERO_POS24 : stage == MONKEY_MIDDLE ? HERO_POS25 : HERO_POS26));
        for (hit = 0; hit < MONKEY_HITS; ++hit) press(&game, BUTTON_ACTION);
        press(&game, BUTTON_RIGHT);
    }
    assert(game.hero.state == HERO_POS27 && !game.hero.dead && game.enemies.stun_ticks);
    press(&game, BUTTON_RIGHT);
    update(&game, 0, 2600);
    assert(game.locks == 3 && !game.hero.has_key && !game.hero.dead);
    start(&game);
    game.hero.state = HERO_POS10;
    game.enemies.bird = BIRD_POS2;
    update(&game, 0, 1000);
    assert(game.hero.dead && game.hero.lives == 2 && game.enemies.paused);
    update(&game, 0, 20);
    assert(game.hero.lives == 2);
    update(&game, 0, 3600);
    assert(!game.hero.dead && game.hero.state == HERO_POS1 && !game.enemies.paused);
    game.hero.state = HERO_POS25; game.hero.floor = 3;
    enemies_change_floor(&game.enemies, 3);
    game.enemies.node = FIGHT_MIDDLEPUNCH2;
    update(&game, 0, 1000);
    assert(game.hero.state == HERO_POS24 && game.hero.lives == 2);
}

int main(void) {
    test_bird_and_balls();
    test_monkey();
    test_entering_ball_kills();
    test_game_integration();
    puts("Enemies: immediate ball collisions, safe jumps/retreat, bird/ball hazards, floor routes, throw slots, monkey timing, nine-hit stages, recovery, knockback and retry passed");
    return 0;
}
