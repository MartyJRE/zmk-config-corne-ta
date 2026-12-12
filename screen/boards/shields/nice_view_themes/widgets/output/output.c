#include <zephyr/kernel.h>
#include "output.h"
#include "widget.h"

/* The badge of the output: USB, or Bluetooth connected, not connected or not
 * bonded. On the peripheral, the Bluetooth badge shows the link to the
 * central. */
static const lv_img_dsc_t *output_icon(const struct status_state *state) {
#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
    switch (state->selected_endpoint.transport) {
    case ZMK_TRANSPORT_USB: return &output_usb;
    case ZMK_TRANSPORT_BLE:
        if (!state->active_profile_bonded) {
            return &output_bt_unbonded;
        }
        return state->active_profile_connected ? &output_bt : &output_bt_no_signal;
    default: return NULL; /* no output: an empty box */
    }
#else
    return state->connected ? &output_bt : &output_bt_no_signal;
#endif
}

/* The badge, centered in the box. Each icon is the full badge, the lit plate included. */
static void draw_output(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    const lv_img_dsc_t *icon = output_icon(state);
    if (icon == NULL) {
        return;
    }

    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);
    canvas_draw_img(canvas, (w - icon->header.w) / 2, (h - icon->header.h) / 2, icon, &img_dsc);
}

WIDGET_DEFINE(output, draw_output, STATE_OUTPUT, 0);
