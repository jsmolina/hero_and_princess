#include "platform.h"

#pragma output REGISTER_SP = 0xe800

void game_capture(void);
static const uint8_t sword_body[SWORD_POSE_COUNT] = {
    HERO_POS17, HERO_POS18, HERO_POS19, HERO_POS20, HERO_POS21,
    HERO_POS22, HERO_POS23, HERO_POS24, HERO_POS24, HERO_POS25,
    HERO_POS25, HERO_POS26, HERO_POS26
};

int main(void) {
    Game game;
    GameInput input = { 0, CONTROL_KEYBOARD, 0, 0 };
    GameEffects effects;
    uint8_t request = *(volatile uint8_t *)0x5b00;
    game_init(&game);
    platform_init();
    platform_draw(&game);
    if (request) {
        game_update(&game, &input, 20, &effects);
        if (request >= 2 && request < 2 + HERO_STATE_COUNT) {
            game.hero.state = request - 2;
            game.hero.has_key = game.hero.has_sword = 1;
            game.hero.item_pose = hero_item_pose[game.hero.state];
            game.hero.support_visible = game.hero.state == HERO_POS14 || game.hero.state == HERO_POS14_1;
        } else if (request >= 100 && request < 100 + SWORD_POSE_COUNT) {
            game.hero.state = sword_body[request - 100];
            game.hero.has_key = game.hero.has_sword = 1;
            game.hero.item_pose = request - 100;
        } else if (request == 200) {
            game.platform_phase = 1;
        } else if (request >= 201 && request < 236) {
            uint8_t id = request - 201;
            game.enemies.bird = game.enemies.monkey = game.enemies.arm = ENEMY_NONE;
            game.enemies.balls[0] = game.enemies.balls[1] = ENEMY_NONE;
            if (id < BIRD_COUNT) game.enemies.bird = id;
            else if ((id -= BIRD_COUNT) < MONKEY_COUNT) game.enemies.monkey = id;
            else if ((id -= MONKEY_COUNT) < ARM_COUNT) game.enemies.arm = id;
            else game.enemies.balls[0] = id - ARM_COUNT;
        } else if (request == 236) {
            game.enemies.balls[0] = BALL_HBTOPSCREENFALLSLEFTFLOOR;
            game.enemies.balls[1] = BALL_HBTOPSCREENFALLSMIDDLE2;
        } else if (request == 237) {
            game.hero.state = HERO_POS14;
            game.hero.support_visible = 1;
            platform_draw(&game);
            game.hero.state = HERO_POS15;
            game.hero.support_visible = 0;
        } else if (request == 240) {
            uint8_t hit;
            game.await_release = 0;
            game.hero.state = HERO_POS24;
            game.hero.floor = 3;
            game.hero.has_key = game.hero.has_sword = 1;
            game.hero.item_pose = SWORD_POS24;
            enemies_change_floor(&game.enemies, 3);
            input.selection = 0;
            for (hit = 0; hit < MONKEY_HITS; ++hit) {
                input.buttons = BUTTON_ACTION;
                game_update(&game, &input, 20, &effects);
                input.buttons = 0;
                game_update(&game, &input, 20, &effects);
            }
            input.buttons = BUTTON_RIGHT;
            game_update(&game, &input, 20, &effects);
        } else if (request >= 241 && request <= 243) {
            platform_draw(&game);
            game.hero.lives = 243 - request;
        } else if (request == 244 || request == 245) {
            input.selection = 0;
            input.restart = 1;
            game_update(&game, &input, 20, &effects);
            if (request == 245) {
                platform_draw(&game);
                input.restart = 0;
                game_update(&game, &input, GAME_TRANSITION_MS, &effects);
            }
        } else if (request == 246 || request == 247) {
            game.mode = GAME_OVER;
            game.hero.lives = 0;
            if (request == 247) {
                platform_draw(&game);
                input.selection = 0;
                game_update(&game, &input, GAME_TRANSITION_MS, &effects);
            }
        } else if (request == 248) {
            game.locks = 0;
        } else if (request >= 249) {
            game.await_release = 0;
            game.hero.state = HERO_POS17;
            game.hero.floor = 2;
            game.hero.has_key = game.hero.has_sword = 1;
            game.hero.item_pose = SWORD_POS17;
            enemies_change_floor(&game.enemies, 2);
            if (request == 252) game.enemies.balls[1] = BALL_HTTOPSCREENRIGHT0;
            else game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT1;
            if (request == 254) {
                game.hero.state = HERO_POS18;
                game.hero.automatic_ticks = 80;
                game.hero.fast_ticks = 24;
                game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT2;
            } else if (request == 255) game.hero.state = HERO_POS21;
            input.selection = 0;
            input.buttons = request == 251 || request == 255 ? BUTTON_RIGHT : BUTTON_LEFT;
            if (request == 250 || request == 253) {
                input.buttons = BUTTON_ACTION;
                game_update(&game, &input, 20, &effects);
                if (request == 253) {
                    game.enemies.balls[0] = BALL_HTTOPSCREENRIGHT2;
                    input.buttons = BUTTON_LEFT;
                    game_update(&game, &input, 20, &effects);
                }
            } else if (request == 254) {
                input.buttons = 0;
                game_update(&game, &input, 10, &effects);
            } else game_update(&game, &input, request == 252 ? 250 : 20, &effects);
        }
        platform_draw(&game);
    }
    game_capture();
    for (;;) {}
}
