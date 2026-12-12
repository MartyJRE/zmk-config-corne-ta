#include <zephyr/kernel.h>
#include "art.h"

/* The state of each art box that plays, given to its timer. */
struct animation {
    lv_obj_t *img;
    const struct art *art;
    uint16_t frame;
};

static struct animation animations[LAYOUT_COUNT];
static size_t animation_count;

static void show_next_frame(lv_timer_t *timer) {
    struct animation *anim = lv_timer_get_user_data(timer);

    anim->frame = (anim->frame + 1) % anim->art->count;
    lv_img_set_src(anim->img, anim->art->frames[anim->frame]);
    // The new period starts now, so the frame stays for its own duration.
    lv_timer_set_period(timer, anim->art->durations[anim->frame]);
}

void art_create(lv_obj_t *parent, const struct box *p) {
    lv_obj_t *img = lv_img_create(parent);
    lv_obj_set_pos(img, SCREEN_HEIGHT - p->y - p->h, p->x);
    lv_img_set_src(img, p->art->frames[0]);

    if (IS_ENABLED(CONFIG_NICE_VIEW_THEMES_ANIMATION) && p->art->count > 1 &&
        animation_count < ARRAY_SIZE(animations)) {
        struct animation *anim = &animations[animation_count++];
        *anim = (struct animation){.img = img, .art = p->art};
        lv_timer_create(show_next_frame, p->art->durations[0], anim);
    }
}
