#include "preview_platform.h"

#pragma output REGISTER_SP = 0xe800

void capture_loading(void);
void capture_background(void);
void capture_statics(void);
void capture_all_segments(void);
void capture_statics_again(void);
void capture_background_again(void);
void capture_loading_again(void);

int main(void) {
    platform_init();
    platform_draw(PAGE_LOADING);
    capture_loading();
    platform_draw(PAGE_BACKGROUND);
    capture_background();
    platform_draw(PAGE_STATICS);
    capture_statics();
    platform_draw(PAGE_ALL_SEGMENTS);
    capture_all_segments();
    platform_draw(PAGE_STATICS);
    capture_statics_again();
    platform_draw(PAGE_BACKGROUND);
    capture_background_again();
    platform_draw(PAGE_LOADING);
    capture_loading_again();
    for (;;) {}
}
