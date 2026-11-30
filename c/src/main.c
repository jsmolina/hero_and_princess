#include "platform.h"

/* Keep the stack below JSP's fixed data block at 0xe840. */
#pragma output REGISTER_SP = 0xe800

int main(void) {
    Game game;
    uint8_t sound_busy_ms = 0;
    game_init(&game);
    platform_init();
    platform_draw(&game);
    for (;;) {
        uint16_t elapsed = platform_wait_frame() + sound_busy_ms;
        GameInput input = platform_read_input(&game);
        GameEffects effects;
        game_update(&game, &input, elapsed, &effects);
        if (effects.redraw) platform_draw(&game);
        if (input.menu || input.restart || game.mode != GAME_PLAYING) platform_stop_sound();
        platform_begin_sound(effects.sound);
        sound_busy_ms = platform_sound_update(elapsed);
    }
}
