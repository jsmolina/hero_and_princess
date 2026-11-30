#include "preview.h"

SoundId preview_update(Preview *preview, const Input *input) {
    if (input->restart) {
        preview->page = PAGE_ALL_SEGMENTS;
    } else if (input->advance) {
        preview->page = (PreviewPage)((preview->page + 1) % PAGE_COUNT);
    }
    return input->sound ? input->sound : (input->advance ? SOUND_KEY_PRESS : SOUND_NONE);
}
