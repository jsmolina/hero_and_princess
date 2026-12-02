#include "game.h"
#include <string.h>

void game_init(Game *game) {
    memset(game, 0, sizeof(*game));
    game->mode = GAME_MENU;
}

static void start_game(Game *game) {
    hero_start(&game->hero);
    enemies_start(&game->enemies);
    game->locks = 4;
    game->platform_phase = game->platform_ms = 0;
    game->transition_ms = 0;
    game->await_release = 1;
    game->mode = GAME_PLAYING;
}

void game_update(Game *game, const GameInput *input, uint16_t elapsed_ms, GameEffects *effects) {
    HeroEffects hero_effects;
    HeroObstacles obstacles;
    EnemyEffects enemy_effects = { 0, 0 };
    uint8_t was_dead;
    memset(effects, 0, sizeof(*effects));
    if (input->menu) {
        game->mode = GAME_MENU;
        game->await_release = 1;
        effects->redraw = 1;
        return;
    }
    if (game->mode == GAME_OVER || game->mode == GAME_RESET) {
        game->transition_ms += elapsed_ms;
        if (game->transition_ms >= GAME_TRANSITION_MS) {
            if (game->mode == GAME_RESET && game->control != CONTROL_NONE) start_game(game);
            else {
                game->mode = GAME_MENU;
                game->await_release = 1;
            }
            effects->redraw = 1;
        }
        return;
    }
    if (input->restart) {
        game->mode = GAME_RESET;
        game->transition_ms = 0;
        effects->redraw = 1;
        return;
    }
    if (game->mode == GAME_MENU) {
        game->enemies.random += elapsed_ms;
        if (game->await_release) {
            if (input->selection || input->buttons) return;
            game->await_release = 0;
        }
        if (input->selection >= CONTROL_KEYBOARD && input->selection <= CONTROL_SINCLAIR) {
            game->control = input->selection;
            start_game(game);
            effects->redraw = 1;
        }
        return;
    }
    if (game->mode != GAME_PLAYING) return;
    if (game->await_release) {
        if (input->buttons) return;
        game->await_release = 0;
    }
    memset(&hero_effects, 0, sizeof(hero_effects));
    was_dead = game->hero.dead;
    enemies_obstacles(&game->enemies, &obstacles);
    hero_update(&game->hero, input->buttons, elapsed_ms, &obstacles, &hero_effects);
    if (was_dead && !game->hero.dead) {
        enemies_start(&game->enemies);
        game->platform_ms = game->platform_phase = 0;
    }
    if (game->hero.floor != game->enemies.floor) {
        enemies_change_floor(&game->enemies, game->hero.floor);
        hero_effects.changed = 1;
    }
    if (hero_effects.sword_hit) enemies_sword_hit(&game->enemies);
    if (hero_effects.lock_opened && game->locks) --game->locks;
    if (hero_effects.unlock_finished && !game->locks) {
        hero_retry(&game->hero);
        enemies_start(&game->enemies);
        game->locks = 4;
        hero_effects.sound = SOUND_TAKE_SWORD;
    }
    if (!game->hero.dead) {
        enemies_update(&game->enemies, game->hero.state, elapsed_ms, &enemy_effects);
        if (enemy_effects.hit == ENEMY_KILL) hero_die(&game->hero, &hero_effects);
        else if (enemy_effects.hit == ENEMY_PUSH) hero_knock_back(&game->hero, &obstacles, &hero_effects);
    }
    if (game->hero.dead) game->enemies.paused = 1;
    if (game->hero.game_over) {
        game->mode = GAME_OVER;
        game->transition_ms = 0;
        hero_effects.changed = 1;
    }
    if (!game->hero.dead) {
        game->platform_ms += elapsed_ms;
        if (game->platform_ms >= 1000) {
            game->platform_ms %= 1000;
            game->platform_phase ^= 1;
            hero_effects.changed = 1;
        }
    }
    effects->redraw = hero_effects.changed || enemy_effects.changed;
    effects->sound = hero_effects.sound;
}
