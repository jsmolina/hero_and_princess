#include "platform.h"

#pragma output REGISTER_SP = 0xe800

void route_setup(void);
uint16_t route_iy(void);
uint8_t route_iff(void);
void route_done(void);

static Game game;
static uint16_t draws;
static uint8_t irq;

static void finish(uint8_t status) {
    volatile uint8_t *result = (volatile uint8_t *)0x5b10;
    result[0] = status;
    result[1] = game.hero.state;
    result[2] = game.hero.lives;
    result[3] = game.locks;
    *(volatile uint16_t *)(result + 4) = route_iy();
    *(volatile uint16_t *)(result + 6) = draws;
    route_done();
    for (;;) {}
}

static void draw(void) {
    platform_draw(&game);
    ++draws;
    if (route_iy() != 0x5c3a) finish(1);
    if (route_iff() != irq) finish(2);
}

static void update(const GameInput *input) {
    GameEffects effects;
    uint16_t elapsed = irq ? platform_wait_frame() : 20;
    /* This fixture isolates rendering/interrupt safety; enemy timing and the
       full nine-hit fights are exercised by enemy_test and game_smoke. */
    game.enemies.paused = 1;
    game.enemies.hits = 1;
    game_update(&game, input, elapsed, &effects);
    if (effects.redraw) draw();
    if (route_iy() != 0x5c3a) finish(1);
}

static void step(uint8_t buttons) {
    GameInput input = { buttons, 0, 0, 0 };
    update(&input);
}

static void press(uint8_t button) {
    step(button);
    step(0);
}

static void await_state(uint8_t state) {
    uint16_t frames = 300;
    while (game.hero.state != state && --frames) step(0);
    if (!frames) finish(3);
}

#define WAIT_FOR(state) (64 | (state))
#define FOLLOW(path) follow(path, sizeof(path))
static const uint8_t ascent[] = {
    BUTTON_RIGHT, BUTTON_RIGHT, BUTTON_ACTION, BUTTON_RIGHT, BUTTON_ACTION,
    BUTTON_RIGHT, BUTTON_ACTION, WAIT_FOR(HERO_POS9), BUTTON_RIGHT,
    BUTTON_ACTION, WAIT_FOR(HERO_POS16), BUTTON_RIGHT, WAIT_FOR(HERO_POS17)
};
static const uint8_t upper_out[] = {
    BUTTON_ACTION, WAIT_FOR(HERO_POS17), BUTTON_LEFT,
    BUTTON_ACTION, WAIT_FOR(HERO_POS19), BUTTON_LEFT, BUTTON_LEFT, BUTTON_LEFT,
    BUTTON_UP, BUTTON_ACTION, BUTTON_ACTION, BUTTON_RIGHT,
    BUTTON_ACTION, BUTTON_ACTION, BUTTON_RIGHT,
    BUTTON_ACTION, BUTTON_ACTION, BUTTON_RIGHT
};
static const uint8_t upper_back[] = {
    BUTTON_LEFT, BUTTON_LEFT, BUTTON_LEFT, BUTTON_DOWN,
    BUTTON_RIGHT, BUTTON_RIGHT, BUTTON_RIGHT, BUTTON_RIGHT
};

static void follow(const uint8_t *path, uint8_t count) {
    while (count--) {
        uint8_t command = *path++;
        if (command & 64) await_state(command & 63);
        else press(command);
    }
}

static void upper_route(uint8_t unlock) {
    uint16_t frames = 200;
    FOLLOW(upper_out);
    if (game.hero.state != HERO_POS27) finish(5);
    if (unlock) {
        press(BUTTON_RIGHT);
        while (game.hero.opening_ticks && --frames) step(0);
    }
    FOLLOW(upper_back);
    if (game.hero.state != HERO_POS17) finish(7);
}

int main(void) {
    uint8_t pass, lap;
    GameInput input = { 0, CONTROL_KEYBOARD, 0, 0 };
    irq = *(volatile uint8_t *)0x5b00;
    route_setup();
    game_init(&game);
    platform_init();
    if (route_iy() != 0x5c3a) finish(1);
    draw();
    update(&input);
    step(0);
    for (pass = 0; pass < 3; ++pass) {
        FOLLOW(ascent);
        for (lap = 0; lap < 8; ++lap) upper_route(lap == 0);
        if (pass < 2) {
            input.selection = 0;
            input.restart = 1;
            update(&input);
            input.restart = 0;
            while (game.mode == GAME_RESET) step(0);
            step(0);
        }
    }
    finish(0);
    return 0;
}
