#ifndef HP_PREVIEW_PLATFORM_H
#define HP_PREVIEW_PLATFORM_H

#include "preview.h"

void platform_init(void);
void platform_wait_frame(void);
Input platform_read_input(void);
void platform_draw(PreviewPage page);
void platform_play_sound(SoundId sound);

#endif
