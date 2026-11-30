#include "platform.h"
#include <intrinsic.h>

#pragma output REGISTER_SP = 0xe800

void sound_begin(void);
void sound_done(void);

int main(void) {
    SoundId sound = *(volatile uint8_t *)0x5b00;
    if (*(volatile uint8_t *)0x5b01) {
        intrinsic_ei();
    } else {
        intrinsic_di();
    }
    sound_begin();
    platform_play_sound(sound);
    sound_done();
    for (;;) {}
}
