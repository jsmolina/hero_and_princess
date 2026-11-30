#ifndef HP_PLATFORM_STATICS_H
#define HP_PLATFORM_STATICS_H

#include "hero.h"

void statics_init(void);
void statics_show(void);
void statics_hide(void);
void statics_draw_hero(const Hero *hero, uint8_t platform_phase);

#endif
