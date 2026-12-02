#include "game.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void update_hero(Hero *hero, uint8_t buttons, uint16_t ms, uint8_t monkey, HeroEffects *effects) {
    const HeroObstacles obstacles = { monkey, { HERO_NO_STATE, HERO_NO_STATE } };
    hero_update(hero, buttons, ms, &obstacles, effects);
}

static void tick(Game *game, uint8_t buttons, uint16_t ms) {
    GameInput input = { buttons, 0, 0, 0 };
    GameEffects effects;
    game_update(game, &input, ms, &effects);
}

static void press(Game *game, uint8_t button) {
    tick(game, button, 20);
    tick(game, 0, 20);
    game->enemies.paused = 1; /* Isolate hero rules; enemy rules have their own tests. */
}

static void wait_ms(Game *game, uint16_t ms) {
    while (ms >= 20) { tick(game, 0, 20); ms -= 20; }
    if (ms) tick(game, 0, ms);
}

static void start(Game *game, uint8_t control) {
    GameInput input = { 0, control, 0, 0 };
    GameEffects effects;
    game_init(game);
    game_update(game, &input, 20, &effects);
    assert(game->mode == GAME_PLAYING && game->control == control);
    tick(game, 0, 20);
}

static void climb(Game *game) {
    press(game, BUTTON_RIGHT); assert(game->hero.state == HERO_POS2);
    press(game, BUTTON_RIGHT); assert(game->hero.has_key && game->hero.state == HERO_POS2);
    press(game, BUTTON_ACTION); assert(game->hero.state == HERO_POS3);
    press(game, BUTTON_RIGHT); assert(game->hero.state == HERO_POS4);
    press(game, BUTTON_ACTION); assert(game->hero.state == HERO_POS5);
    press(game, BUTTON_RIGHT); assert(game->hero.state == HERO_POS6);
    press(game, BUTTON_ACTION); wait_ms(game, 1100); assert(game->hero.state == HERO_POS9);
    press(game, BUTTON_RIGHT); assert(game->hero.state == HERO_POS10);
    press(game, BUTTON_ACTION);
    wait_ms(game, 4100); assert(game->hero.state == HERO_POS16 || game->hero.state == HERO_POS17);
    if (game->hero.state == HERO_POS17) press(game, BUTTON_RIGHT);
    /* A separate focused pickup test below covers the narrow pos16 window. */
}

static void test_transitions(void) {
    Game game;
    start(&game, CONTROL_KEYBOARD);
    press(&game, BUTTON_LEFT); assert(game.hero.state == HERO_POS1);
    press(&game, BUTTON_RIGHT); press(&game, BUTTON_ACTION);
    assert(game.hero.state == HERO_POS3);
    wait_ms(&game, 500); press(&game, BUTTON_RIGHT);
    wait_ms(&game, 1500); assert(game.hero.state == HERO_POS4);
    press(&game, BUTTON_ACTION); wait_ms(&game, 1100); assert(game.hero.state == HERO_POS4);
    start(&game, CONTROL_KEYBOARD);
    tick(&game, BUTTON_LEFT | BUTTON_RIGHT | BUTTON_ACTION, 20);
    assert(game.hero.state == HERO_POS2);
    tick(&game, BUTTON_RIGHT, 80); assert(game.hero.has_key);
}

static void test_sword_and_guards(void) {
    Hero hero;
    HeroEffects effects;
    hero_start(&hero);
    hero.state = HERO_POS16;
    memset(&effects, 0, sizeof(effects));
    update_hero(&hero, BUTTON_RIGHT, 20, MONKEY_NONE, &effects);
    assert(hero.has_sword && hero.state == HERO_POS16 && effects.sound == SOUND_TAKE_SWORD);
    update_hero(&hero, 0, 1000, MONKEY_NONE, &effects);
    assert(hero.state == HERO_POS17 && hero.item_pose == SWORD_POS17);
    hero.state = HERO_POS24; hero.item_pose = SWORD_POS24;
    hero.previous_action = HERO_IDLE;
    update_hero(&hero, BUTTON_RIGHT, 20, MONKEY_LEFT, &effects);
    assert(hero.state == HERO_POS24);
    update_hero(&hero, 0, 20, MONKEY_NONE, &effects);
    update_hero(&hero, BUTTON_RIGHT, 20, MONKEY_NONE, &effects);
    assert(hero.state == HERO_POS25);
    update_hero(&hero, 0, 20, MONKEY_NONE, &effects);
    update_hero(&hero, BUTTON_ACTION, 20, MONKEY_MIDDLE, &effects);
    assert(hero.state == HERO_POS25 && hero.item_pose == SWORD_POS25_2 && effects.sword_hit);
    update_hero(&hero, 0, 20, MONKEY_NONE, &effects);
    update_hero(&hero, BUTTON_ACTION, 20, MONKEY_MIDDLE, &effects);
    assert(hero.item_pose == SWORD_POS25);
    hero.state = HERO_POS17;
    hero.previous_action = HERO_IDLE;
    update_hero(&hero, BUTTON_RIGHT, 20, MONKEY_NONE, &effects);
    assert(hero.state == HERO_POS16_1 && !hero.has_sword && hero.floor == 1);
}

static void test_lifecycle(void) {
    Game game;
    GameEffects effects;
    GameInput input = { 0, 0, 0, 0 };
    uint8_t life, lock;
    start(&game, CONTROL_SINCLAIR);
    for (lock = 0; lock < 4; ++lock) {
        game.hero.state = HERO_POS27;
        game.hero.has_key = 1;
        game.hero.previous_action = HERO_IDLE;
        press(&game, BUTTON_RIGHT);
        assert(game.locks == 3 - lock && game.hero.opening_ticks);
        wait_ms(&game, 2600);
        assert(!game.hero.has_key && !game.hero.opening_ticks);
        if (lock < 3) assert(game.hero.state == HERO_POS27);
    }
    assert(game.locks == 4 && game.hero.state == HERO_POS1 && game.hero.lives == 3);
    for (life = 3; life; --life) {
        game.hero.state = HERO_POS9;
        game.hero.previous_action = HERO_IDLE;
        press(&game, BUTTON_LEFT);
        assert(game.hero.dead && game.hero.lives == life - 1);
        if (life == 1) {
            uint16_t frame;
            for (frame = 0; frame < 180; ++frame) tick(&game, BUTTON_ACTION, 20);
        } else {
            wait_ms(&game, 3600);
        }
        if (life > 1) assert(game.hero.state == HERO_POS1 && !game.hero.dead);
    }
    assert(game.mode == GAME_OVER);
    press(&game, BUTTON_ACTION);
    assert(game.mode == GAME_OVER);
    wait_ms(&game, GAME_TRANSITION_MS);
    assert(game.mode == GAME_MENU);
    input.buttons = BUTTON_ACTION;
    game_update(&game, &input, 20, &effects);
    assert(game.mode == GAME_MENU);
    input.buttons = 0;
    game_update(&game, &input, 20, &effects);
    input.selection = CONTROL_SINCLAIR;
    game_update(&game, &input, 20, &effects);
    assert(game.mode == GAME_PLAYING && game.hero.lives == 3);
    input.menu = 1;
    game_update(&game, &input, 20, &effects);
    assert(game.mode == GAME_MENU);
}

static void test_reset_and_menu(void) {
    Game game;
    GameEffects effects;
    GameInput input = { 0, 0, 0, 1 };
    uint8_t control;
    game_init(&game);
    game_update(&game, &input, 20, &effects);
    assert(game.mode == GAME_RESET && effects.redraw);
    input.restart = 0;
    game_update(&game, &input, GAME_TRANSITION_MS, &effects);
    assert(game.mode == GAME_MENU && game.control == CONTROL_NONE);
    for (control = CONTROL_KEYBOARD; control <= CONTROL_SINCLAIR; ++control) {
        start(&game, control);
        game.hero.lives = 1;
        game.hero.has_key = 1;
        input.restart = 1;
        game_update(&game, &input, 20, &effects);
        assert(game.mode == GAME_RESET && game.control == control);
        input.restart = 0;
        input.buttons = BUTTON_RIGHT | BUTTON_ACTION;
        game_update(&game, &input, GAME_TRANSITION_MS-1, &effects);
        assert(game.mode == GAME_RESET && game.hero.lives == 1 && game.hero.has_key);
        game_update(&game, &input, 1, &effects);
        assert(game.mode == GAME_PLAYING && game.hero.lives == 3 && !game.hero.has_key);
        assert(game.hero.state == HERO_POS1 && game.await_release && game.locks == 4);
        game_update(&game, &input, 100, &effects);
        assert(game.hero.state == HERO_POS1);
        input.buttons = 0;
        game_update(&game, &input, 20, &effects);
        press(&game, BUTTON_RIGHT);
        assert(game.hero.state == HERO_POS2);
    }
    game.mode = GAME_OVER;
    game.transition_ms = 0;
    input.selection = CONTROL_KEYBOARD;
    game_update(&game, &input, GAME_TRANSITION_MS, &effects);
    assert(game.mode == GAME_MENU);
    game_update(&game, &input, 20, &effects);
    assert(game.mode == GAME_MENU); /* A held menu number must be released. */
    input.selection = CONTROL_NONE;
    game_update(&game, &input, 20, &effects);
    input.selection = CONTROL_KEYBOARD;
    game_update(&game, &input, 20, &effects);
    assert(game.mode == GAME_PLAYING);
}

int main(void) {
    Game game;
    uint8_t control;
    test_transitions();
    test_sword_and_guards();
    test_lifecycle();
    test_reset_and_menu();
    for (control = CONTROL_KEYBOARD; control <= CONTROL_SINCLAIR; ++control) {
        start(&game, control);
        climb(&game);
    }
    puts("Hero FSM: movement, timed transitions, inventory, guard/combat hooks, four locks, lives and all menu choices passed");
    return 0;
}
