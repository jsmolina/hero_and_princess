#include "platform.h"
#include <input.h>
#include <spectrum.h>

static struct in_UDK keys = { IN_KEY_SCANCODE_SPACE, IN_KEY_SCANCODE_p, IN_KEY_SCANCODE_o, IN_KEY_SCANCODE_a, IN_KEY_SCANCODE_q };
static uint8_t previous_menu, previous_restart;

GameInput platform_read_input(const Game *game) {
    GameInput input;
    uint8_t menu = in_KeyPressed(IN_KEY_SCANCODE_m) != 0;
    uint8_t restart = in_KeyPressed(IN_KEY_SCANCODE_r) != 0;
    input.menu = menu && !previous_menu;
    input.restart = restart && !previous_restart;
    previous_menu = menu;
    previous_restart = restart;
    input.buttons = input.selection = 0;
    if (game->mode == GAME_MENU) {
        input.selection = in_KeyPressed(IN_KEY_SCANCODE_1) ? CONTROL_KEYBOARD
            : in_KeyPressed(IN_KEY_SCANCODE_2) ? CONTROL_KEMPSTON
            : in_KeyPressed(IN_KEY_SCANCODE_3) ? CONTROL_SINCLAIR : CONTROL_NONE;
    } else if (game->control == CONTROL_KEYBOARD) {
        input.buttons = in_JoyKeyboard(&keys);
    } else if (game->control == CONTROL_KEMPSTON) {
        input.buttons = in_JoyKempston();
    } else if (game->control == CONTROL_SINCLAIR) {
        input.buttons = in_JoySinclair1();
    }
    return input;
}
