#ifndef HP_PLATFORM_H
#define HP_PLATFORM_H

#include "game.h"

void platform_init(void);
uint16_t platform_wait_frame(void);
GameInput platform_read_input(const Game *game);
void platform_draw(const Game *game);
void platform_play_sound(SoundId sound);
void platform_begin_sound(SoundId sound);
void platform_stop_sound(void);
uint8_t platform_sound_update(uint16_t elapsed_ms);

#endif
