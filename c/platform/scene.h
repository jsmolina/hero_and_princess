#ifndef HP_SCENE_H
#define HP_SCENE_H
#include <stdint.h>
void scene_clear(void);
void scene_text(uint8_t row, uint8_t col, const char *message);
#endif
