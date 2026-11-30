#include "platform.h"
#pragma output REGISTER_SP = 0xe800
void input_capture(void);

int main(void) {
    Game game;
    uint8_t poll;
    game.mode = *(volatile uint8_t *)0x5b00;
    game.control = *(volatile uint8_t *)0x5b01;
    for (poll = 0; poll < 2; ++poll) {
        GameInput input = platform_read_input(&game);
        volatile uint8_t *output = (volatile uint8_t *)(0x5b10 + poll * 4);
        output[0] = input.buttons;
        output[1] = input.selection;
        output[2] = input.menu;
        output[3] = input.restart;
    }
    input_capture();
    for (;;) {}
}
