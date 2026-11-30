#ifndef HP_PREVIEW_H
#define HP_PREVIEW_H

#include <stdint.h>
#include "sound.h"

typedef enum {
    PAGE_LOADING,
    PAGE_BACKGROUND,
    PAGE_STATICS,
    PAGE_ALL_SEGMENTS,
    PAGE_COUNT
} PreviewPage;

typedef struct {
    uint8_t advance;
    uint8_t restart;
    SoundId sound;
} Input;

typedef struct {
    PreviewPage page;
} Preview;

SoundId preview_update(Preview *preview, const Input *input);

#endif
