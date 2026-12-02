#ifndef HP_SOUND_H
#define HP_SOUND_H

#include <stdint.h>

typedef uint8_t SoundId;
enum {
    SOUND_NONE,
    SOUND_KEY_PRESS,
    SOUND_TAKE_KEY,
    SOUND_TAKE_SWORD,
    SOUND_DEATH,
    SOUND_COUNT
};

#endif
