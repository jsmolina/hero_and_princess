#ifndef HP_CONTROLS_H
#define HP_CONTROLS_H

#include <stdint.h>

typedef uint8_t ControlMode;
enum { CONTROL_NONE, CONTROL_KEYBOARD, CONTROL_KEMPSTON, CONTROL_SINCLAIR };
enum { BUTTON_UP = 1, BUTTON_DOWN = 2, BUTTON_LEFT = 4, BUTTON_RIGHT = 8, BUTTON_ACTION = 128 };

typedef struct {
    uint8_t buttons;
    ControlMode selection;
    uint8_t menu;
    uint8_t restart;
} GameInput;

#endif
