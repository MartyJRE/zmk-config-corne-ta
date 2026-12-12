#include <zephyr/kernel.h>
#include "output.h"
#include "widget.h"

/* The icon of the output: USB, or Bluetooth connected, not connected or not
 * bonded. On the peripheral, the Bluetooth icon shows the link to the
 * central. */
static const lv_img_dsc_t *output_icon(const struct status_state *state,
                                       const struct output_icons *icons) {
#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
    switch (state->selected_endpoint.transport) {
    case ZMK_TRANSPORT_USB: return icons->usb;
    case ZMK_TRANSPORT_BLE:
        if (!state->active_profile_bonded) {
            return icons->bt_unbonded;
        }
        return state->active_profile_connected ? icons->bt : icons->bt_no_signal;
    default: return NULL; /* no output: an empty box */
    }
#else
    return state->connected ? icons->bt : icons->bt_no_signal;
#endif
}

void draw_output_icon(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state,
                      const struct output_icons *icons) {
    const lv_img_dsc_t *icon = output_icon(state, icons);
    if (icon == NULL) {
        return;
    }

    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);
    canvas_draw_img(canvas, (w - icon->header.w) / 2, (h - icon->header.h) / 2, icon, &img_dsc);
}

/* The badge. Each icon is the full badge, the lit plate included. */
static void draw_output(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    static const struct output_icons icons = {
        .usb = &output_usb,
        .bt = &output_bt,
        .bt_no_signal = &output_bt_no_signal,
        .bt_unbonded = &output_bt_unbonded,
    };
    draw_output_icon(canvas, w, h, state, &icons);
}

WIDGET_DEFINE(output, draw_output, STATE_OUTPUT, 0);
