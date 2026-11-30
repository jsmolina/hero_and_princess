#ifndef HP_GAME_H
#define HP_GAME_H

#include "hero.h"
#include "enemies.h"

enum { GAME_MENU, GAME_PLAYING, GAME_OVER, GAME_RESET };
#define GAME_TRANSITION_MS 2000
typedef struct {
    Hero hero;
    Enemies enemies;
    uint8_t mode, locks, platform_phase, await_release;
    ControlMode control;
    uint16_t platform_ms;
    uint16_t transition_ms;
} Game;
typedef struct { uint8_t redraw; SoundId sound; } GameEffects;

void game_init(Game *game);
void game_update(Game *game, const GameInput *input, uint16_t elapsed_ms, GameEffects *effects);

#endif
