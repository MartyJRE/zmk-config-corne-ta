#include <zephyr/kernel.h>
#include <zephyr/sys/util.h>
#include "widget.h"

/* The px between the parts, as in tools/gen_assets.py. */
#define SKULL_COLUMN_GAP -1   /* between neighbor columns: they overlap 1 px, in other rows */
#define SKULL_ROW_GAP 1       /* between the top row and the bottom row */
#define SKULL_INDICATOR_GAP 1 /* between the indicator and the active skull */

#define PROFILE_COUNT 5

/* Draw icon centered on the column whose center is at cx. */
static void draw_centered(lv_obj_t *canvas, int32_t cx, int32_t y, const lv_img_dsc_t *icon,
                          lv_draw_image_dsc_t *img_dsc) {
    canvas_draw_img(canvas, cx - icon->header.w / 2, y, icon, img_dsc);
}

/* One column for each Bluetooth profile, in a zig-zag: the skulls of
 * profiles 1, 3 and 5 are in the top row, and those of profiles 2 and 4 in
 * the bottom row. The active profile has the skull with crossed bones
 * (assets/active.png) and the indicator (assets/indicator.png) above it, the
 * others assets/inactive.png. A skull icon is centered on its column and sits on
 * the bottom line of its row, so the bones can go above and to the sides
 * of the skull. The group is centered in the box, with room above the top
 * row for the indicator. */
static void draw_profiles_skulls(lv_obj_t *canvas, int32_t w, int32_t h,
                                 const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    const lv_img_dsc_t *on = &profiles_skulls_active;
    const lv_img_dsc_t *off = &profiles_skulls_inactive;
    const lv_img_dsc_t *indicator = &profiles_skulls_indicator;

    const int32_t widest = MAX(MAX(on->header.w, off->header.w), indicator->header.w);
    const int32_t row_h = MAX(on->header.h, off->header.h);
    const int32_t above = indicator->header.h + SKULL_INDICATOR_GAP;
    const int32_t step = off->header.w + SKULL_COLUMN_GAP;

    const int32_t group_w = (PROFILE_COUNT - 1) * step + widest;
    const int32_t group_h = above + 2 * row_h + SKULL_ROW_GAP;
    const int32_t x = (w - group_w) / 2 + widest / 2;
    const int32_t top_row_y = (h - group_h) / 2 + above;
    const int32_t bottom_row_y = top_row_y + row_h + SKULL_ROW_GAP;

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const int32_t cx = x + i * step;
        const bool active = i == state->active_profile_index;
        const lv_img_dsc_t *skull = active ? on : off;
        const int32_t row_y = i % 2 == 0 ? top_row_y : bottom_row_y;
        const int32_t skull_y = row_y + row_h - skull->header.h;

        draw_centered(canvas, cx, skull_y, skull, &img_dsc);
        if (active) {
            draw_centered(canvas, cx, skull_y - SKULL_INDICATOR_GAP - indicator->header.h,
                          indicator, &img_dsc);
        }
    }
}

WIDGET_DEFINE(profiles_skulls, draw_profiles_skulls, STATE_OUTPUT, 0);
