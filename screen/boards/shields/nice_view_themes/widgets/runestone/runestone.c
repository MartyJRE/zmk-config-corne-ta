#include "../output/output.h"
#include "widget.h"
#include <zephyr/kernel.h>

/* The output as a runestone: lit when it is connected, cracked when the host
 * is out of reach, and dotted when the profile is free to pair. */
static void draw_runestone(lv_obj_t *canvas, int32_t w, int32_t h,
                           const struct status_state *state) {
    static const struct output_icons icons = {
        .usb = &runestone_usb,
        .bt = &runestone_bt,
        .bt_no_signal = &runestone_bt_no_signal,
        .bt_unbonded = &runestone_bt_unbonded,
    };
    draw_output_icon(canvas, w, h, state, &icons);
}

WIDGET_DEFINE(runestone, draw_runestone, STATE_OUTPUT, 0);
