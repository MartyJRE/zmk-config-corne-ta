#include "widget.h"
#include <zephyr/kernel.h>

/* As many as the keyboard has: CONFIG_BT_MAX_PAIRED less the split peripherals.
 */
#if IS_ENABLED(CONFIG_ZMK_BLE)
#include <zmk/ble.h>
#define PROFILE_COUNT ZMK_BLE_PROFILE_COUNT
#else
#define PROFILE_COUNT 5
#endif
#define GEM_GAP 8 /* px between two gems, as in tools/gen_assets.py */

/* One gem for each Bluetooth profile, in a row centered in the box:
 * profiles_gems_active for the active profile and profiles_gems_inactive
 * for the others (assets/active.png and assets/inactive.png, both the same
 * size). */
static void draw_profiles_gems(lv_obj_t *canvas, int32_t w, int32_t h,
                               const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);

    const int32_t icon_w = profiles_gems_active.header.w;
    const int32_t icon_h = profiles_gems_active.header.h;
    const int32_t spacing = icon_w + GEM_GAP;
    const int32_t x = (w - (PROFILE_COUNT - 1) * spacing - icon_w) / 2;
    const int32_t y = (h - icon_h) / 2;

    for (int i = 0; i < PROFILE_COUNT; i++) {
        const lv_img_dsc_t *icon =
            i == state->active_profile_index ? &profiles_gems_active : &profiles_gems_inactive;
        canvas_draw_img(canvas, x + i * spacing, y, icon, &img_dsc);
    }
}

WIDGET_DEFINE(profiles_gems, draw_profiles_gems, STATE_OUTPUT, 0);
