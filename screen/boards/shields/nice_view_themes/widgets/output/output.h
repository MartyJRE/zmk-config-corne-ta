#pragma once

#include <lvgl.h>
#include <zmk/endpoints.h>
#include "util.h"

#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
struct output_status_state {
    struct zmk_endpoint_instance selected_endpoint;
    int active_profile_index;
    bool active_profile_connected;
    bool active_profile_bonded;
};
#else
struct peripheral_status_state {
    bool connected;
};
#endif

struct output_icons {
    const lv_img_dsc_t *usb, *bt, *bt_no_signal, *bt_unbonded;
};

/* Draw the icon of the output in the middle of a w x h box. */
void draw_output_icon(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state,
                      const struct output_icons *icons);
