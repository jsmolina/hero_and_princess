#include "preview_platform.h"
#include "preview.h"

/* Keep the stack below JSP's fixed data block at 0xe840. */
#pragma output REGISTER_SP = 0xe800

int main(void) {
    Preview preview = { PAGE_ALL_SEGMENTS };

    platform_init();
    platform_draw(preview.page);
    for (;;) {
        Input input;
        SoundId sound;
        PreviewPage previous_page = preview.page;

        platform_wait_frame();
        input = platform_read_input();
        sound = preview_update(&preview, &input);
        if (preview.page != previous_page) {
            platform_draw(preview.page);
        }
        platform_play_sound(sound);
    }
}
