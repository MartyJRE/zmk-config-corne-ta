#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/random/random.h>
#include <zephyr/sys/atomic.h>

#include <zmk/event_manager.h>
#include <zmk/events/activity_state_changed.h>

#include "art.h"
#include "art_codec.h"

#define GALLERY_MS (CONFIG_NICE_VIEW_THEMES_GALLERY_MINUTES * 60 * MSEC_PER_SEC)

/* Bit 0 is the background and bit 1 is lit. LVGL white shows as the dark
 * background, and LVGL black as a lit pixel. */
static const uint8_t palette[ART_PALETTE_SIZE] = {
#if CONFIG_NICE_VIEW_WIDGET_INVERTED
    0x00, 0x00, 0x00, 0xff, 0xff, 0xff, 0xff, 0xff,
#else
    0xff, 0xff, 0xff, 0xff, 0x00, 0x00, 0x00, 0xff,
#endif
};

/* The state of each art box. The buffer of the box holds the frame on display,
 * from which coder makes the next one. */
struct animation {
    const struct box *box;
    lv_obj_t *img;
    lv_img_dsc_t image;
    struct art_coder coder;
    uint8_t changed[2 * LAYOUT_ART_BYTES]; /* for coder */
    uint32_t scene_start;
    atomic_val_t wakes;
    uint16_t frame;
    uint8_t scene;
};

static struct animation animations[MAX(LAYOUT_ART_COUNT, 1)];
static size_t animation_count;

/* Counts the wakes from idle. The listener does not run in the display thread,
 * so it must not call LVGL: the timers compare the count instead. */
static atomic_t wake_count;

static int art_activity_listener(const zmk_event_t *eh) {
    const struct zmk_activity_state_changed *ev = as_zmk_activity_state_changed(eh);

    if (ev != NULL && ev->state == ZMK_ACTIVITY_ACTIVE) {
        atomic_inc(&wake_count);
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(nice_view_themes_art, art_activity_listener);
ZMK_SUBSCRIPTION(nice_view_themes_art, zmk_activity_state_changed);

/* Decode the frame anim->frame of the scene into the buffer and show it. */
static void show_frame(struct animation *anim) {
    const struct box *p = anim->box;
    const struct art_size size = {.w = p->h, .h = p->w, .stride = DIV_ROUND_UP(p->h, 8)};

    if (anim->frame == 0) {
        art_decode_start(&anim->coder, p->arts[anim->scene]->data, &size);
    }
    art_decode_frame(&anim->coder, p->buf + ART_PALETTE_SIZE, &size);

    lv_image_cache_drop(&anim->image);
    lv_img_set_src(anim->img, &anim->image);
}

static void start_scene(struct animation *anim, uint8_t scene) {
    anim->scene = scene;
    anim->frame = 0;
    anim->scene_start = lv_tick_get();
    anim->wakes = atomic_get(&wake_count);
}

static bool scene_is_over(const struct animation *anim) {
    if (anim->box->art_count < 2) {
        return false;
    }
    return atomic_get(&wake_count) != anim->wakes ||
           (GALLERY_MS > 0 && lv_tick_elaps(anim->scene_start) >= GALLERY_MS);
}

static uint32_t frame_ms(const struct animation *anim) {
    const struct art *art = anim->box->arts[anim->scene];

    /* A still image has no duration. */
    return art->count > 1 ? art->durations[anim->frame] : MSEC_PER_SEC;
}

static void show_next_frame(lv_timer_t *timer) {
    struct animation *anim = lv_timer_get_user_data(timer);
    const uint16_t count = anim->box->arts[anim->scene]->count;

    if (scene_is_over(anim)) {
        start_scene(anim, (anim->scene + 1) % anim->box->art_count);
        show_frame(anim);
    } else if (count > 1) {
        anim->frame = (anim->frame + 1) % count;
        show_frame(anim);
    }
    // The new period starts now, so the frame stays for its own duration.
    lv_timer_set_period(timer, frame_ms(anim));
}

void art_create(lv_obj_t *parent, const struct box *p) {
    if (animation_count >= ARRAY_SIZE(animations)) {
        return;
    }

    struct animation *anim = &animations[animation_count++];

    memcpy(p->buf, palette, sizeof(palette));
    anim->box = p;
    anim->coder.changed = anim->changed;
    anim->image = (lv_img_dsc_t){
        .header.cf = LV_COLOR_FORMAT_I1,
        .header.w = p->h,
        .header.h = p->w,
        .data_size = ART_BUF_SIZE(p->w, p->h),
        .data = p->buf,
    };
    anim->img = lv_img_create(parent);
    lv_obj_set_pos(anim->img, SCREEN_HEIGHT - p->y - p->h, p->x);
    start_scene(anim, p->art_count > 1 ? sys_rand32_get() % p->art_count : 0);
    show_frame(anim);

    if (IS_ENABLED(CONFIG_NICE_VIEW_THEMES_ANIMATION) &&
        (p->arts[anim->scene]->count > 1 || p->art_count > 1)) {
        lv_timer_create(show_next_frame, frame_ms(anim), anim);
    }
}
