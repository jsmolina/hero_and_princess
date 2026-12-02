#include "hero.h"
#include <string.h>

static void request_sound(HeroEffects *effects, SoundId sound) {
    if (sound > effects->sound) effects->sound = sound;
}

void hero_die(Hero *hero, HeroEffects *effects) {
    if (hero->dead || hero->game_over) return;
    hero->dead = 1;
    hero->death_ticks = 14;
    --hero->lives;
    effects->changed = 1;
    request_sound(effects, SOUND_DEATH);
}

void hero_retry(Hero *hero) {
    uint8_t lives = hero->lives;
    memset(hero, 0, sizeof(*hero));
    hero->state = HERO_POS1;
    hero->item_pose = HERO_NO_POSE;
    hero->lives = lives;
    hero->visible = 1;
    hero->floor = 1;
    hero->previous_action = HERO_IDLE;
}

void hero_start(Hero *hero) {
    hero->lives = 3;
    hero_retry(hero);
}

static void enter_state(Hero *hero, uint8_t state, const HeroObstacles *obstacles, HeroEffects *effects) {
    if (hero->state == HERO_POS17 && state == HERO_POS16_1) {
        hero->has_sword = 0;
        hero->floor = 1;
    } else if (state == HERO_POS24) {
        hero->floor = 3;
    } else if (state == HERO_POS23 || state == HERO_POS17) {
        hero->floor = 2;
    }
    hero->state = state;
    hero->automatic_ticks = 0;
    hero->support_visible = state == HERO_POS14 || state == HERO_POS14_1;
    hero->item_pose = hero->has_sword ? hero_item_pose[state] : HERO_NO_POSE;
    if (hero->has_key && state == HERO_POS26) hero->item_pose = SWORD_POS26;
    effects->changed = 1;
    /* Check every entered pose immediately, before another input repeat can
       step past it. This includes jumping, landing, and movement either way. */
    if (hero_nodes[state].fatal || state == obstacles->ball_victims[0]
        || state == obstacles->ball_victims[1]) hero_die(hero, effects);
}

void hero_knock_back(Hero *hero, const HeroObstacles *obstacles, HeroEffects *effects) {
    const HeroTransition *left = &hero_nodes[hero->state].input[HERO_LEFT];
    if (!hero->dead && left->kind == TRANSITION_MOVE) enter_state(hero, left->target, obstacles, effects);
}

static uint8_t blocked(uint8_t target, uint8_t monkey) {
    return (target == HERO_POS25 && monkey == MONKEY_LEFT)
        || (target == HERO_POS26 && monkey == MONKEY_MIDDLE)
        || (target == HERO_POS27 && monkey == MONKEY_RIGHT);
}

static void move(Hero *hero, uint8_t action, const HeroObstacles *obstacles, HeroEffects *effects) {
    const HeroTransition *transition;
    uint8_t monkey = obstacles->monkey;
    if (hero->dead || hero->opening_ticks || hero->game_over || action == HERO_IDLE) return;
    request_sound(effects, SOUND_KEY_PRESS);
    transition = &hero_nodes[hero->state].input[action];
    switch (transition->kind) {
    case TRANSITION_MOVE:
        enter_state(hero, transition->target, obstacles, effects);
        break;
    case TRANSITION_GUARDED:
        if (!blocked(transition->target, monkey)) enter_state(hero, transition->target, obstacles, effects);
        break;
    case TRANSITION_KEY:
        if (!hero->has_key) {
            hero->has_key = 1;
            effects->changed = 1;
            request_sound(effects, SOUND_TAKE_KEY);
        }
        break;
    case TRANSITION_SWORD:
        if (!hero->has_sword) {
            hero->has_sword = 1;
            effects->changed = 1;
            request_sound(effects, SOUND_TAKE_SWORD);
        }
        break;
    case TRANSITION_UNLOCK:
        if (hero->has_key) {
            hero->opening_ticks = 10;
            effects->lock_opened = effects->changed = 1;
            request_sound(effects, SOUND_TAKE_KEY);
        }
        break;
    case TRANSITION_FIGHT:
        if (hero->has_sword) {
            if (hero->item_pose == HERO_NO_POSE) hero->item_pose = hero_item_pose[hero->state];
            if (hero->item_pose != HERO_NO_POSE) {
                uint8_t next = sword_swing_next[hero->item_pose];
                if (next != HERO_NO_POSE) hero->item_pose = next;
                effects->sword_hit = (hero->state == HERO_POS24 && monkey == MONKEY_LEFT)
                    || (hero->state == HERO_POS25 && monkey == MONKEY_MIDDLE)
                    || (hero->state == HERO_POS26 && monkey == MONKEY_RIGHT);
                effects->changed = 1;
            }
        }
        break;
    default:
        break;
    }
}

static void fast_tick(Hero *hero, const HeroObstacles *obstacles, HeroEffects *effects) {
    if (hero->dead) {
        if (hero->death_ticks) {
            --hero->death_ticks;
            hero->visible = !(hero->death_ticks & 1);
            effects->changed = 1;
            if (!hero->death_ticks) {
                if (!hero->lives) hero->game_over = 1;
                else hero_retry(hero);
            }
        }
        return;
    }
    if (hero->opening_ticks) {
        --hero->opening_ticks;
        if (!hero->opening_ticks) {
            hero->has_key = 0;
            effects->unlock_finished = effects->changed = 1;
        }
    }
    if (hero_nodes[hero->state].automatic != HERO_NO_STATE && hero->automatic_ticks >= 80) {
        enter_state(hero, hero_nodes[hero->state].automatic, obstacles, effects);
    }
}

void hero_update(Hero *hero, uint8_t buttons, uint16_t elapsed_ms, const HeroObstacles *obstacles, HeroEffects *effects) {
    uint8_t action = (buttons & BUTTON_RIGHT) ? HERO_RIGHT : (buttons & BUTTON_LEFT) ? HERO_LEFT
        : (buttons & BUTTON_UP) ? HERO_UP : (buttons & BUTTON_DOWN) ? HERO_DOWN
        : (buttons & BUTTON_ACTION) ? HERO_ACTION : HERO_IDLE;
    if (action != hero->previous_action) {
        hero->previous_action = action;
        hero->repeat_ticks = 0;
        move(hero, action, obstacles, effects);
    }
    hero->elapsed_remainder += elapsed_ms;
    while (hero->elapsed_remainder >= 10) {
        hero->elapsed_remainder -= 10;
        if (!hero->dead && hero_nodes[hero->state].automatic != HERO_NO_STATE) ++hero->automatic_ticks;
        if (action != HERO_IDLE && ++hero->repeat_ticks >= 10) {
            hero->repeat_ticks = 0;
            move(hero, action, obstacles, effects);
        }
        if (++hero->fast_ticks == 25) {
            hero->fast_ticks = 0;
            fast_tick(hero, obstacles, effects);
        }
    }
}
