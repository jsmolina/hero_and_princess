#include "platform.h"
#include "beeper_patterns.h"

void beeper_tone(uint16_t period, uint16_t cycles) __smallc __z88dk_callee;
void beeper_rest(uint16_t quarter_ms) __z88dk_fastcall;

#ifndef HP_GAME_BUILD
void platform_play_sound(SoundId sound) {
    const BeeperPattern *pattern;
    uint8_t repeat, step;

    if (sound == SOUND_NONE || sound >= SOUND_COUNT) {
        return;
    }
    pattern = &beeper_patterns[sound];
    for (repeat = 0; repeat < pattern->repeat_count; ++repeat) {
        for (step = 0; step < pattern->step_count; ++step) {
            const BeeperStep *note = &pattern->steps[step];
            if (note->period) {
                beeper_tone(note->period, note->count);
            } else {
                beeper_rest(note->count);
            }
        }
        if (repeat + 1 < pattern->repeat_count) {
            beeper_rest(pattern->repeat_gap);
        }
    }
}
#endif

#ifdef HP_GAME_BUILD
static const BeeperPattern *active;
static uint8_t next_step, repetition, fresh;
static uint16_t wait_qms;

void platform_stop_sound(void) {
    active = 0;
    wait_qms = 0;
}

void platform_begin_sound(SoundId sound) {
    if (!sound || sound >= SOUND_COUNT || (sound == SOUND_KEY_PRESS && active)) return;
    active = &beeper_patterns[sound];
    next_step = repetition = 0;
    wait_qms = 0;
    fresh = 1;
}

uint8_t platform_sound_update(uint16_t elapsed_ms) {
    uint16_t elapsed = fresh ? 0 : elapsed_ms * 4;
    fresh = 0;
    while (active) {
        const BeeperStep *note;
        if (elapsed < wait_qms) {
            wait_qms -= elapsed;
            return 0;
        }
        elapsed -= wait_qms;
        wait_qms = 0;
        if (next_step == active->step_count) {
            next_step = 0;
            if (++repetition == active->repeat_count) {
                platform_stop_sound();
                return 0;
            }
            wait_qms = active->repeat_gap;
            continue;
        }
        note = &active->steps[next_step++];
        if (!note->period) {
            wait_qms = note->count;
            continue;
        }
        beeper_tone(note->period, note->count);
        wait_qms = (uint16_t)note->tone_ms * 4;
        return note->tone_ms;
    }
    return 0;
}
#endif
