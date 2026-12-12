#pragma once

#include <lvgl.h>
#include <zephyr/kernel.h>
#include "util.h"
#include "layout.h"

struct zmk_widget_screen {
    sys_snode_t node;
    lv_obj_t *obj;
    lv_obj_t *scratch;             /* the portrait canvas that widgets draw on */
    lv_obj_t *boxes[LAYOUT_COUNT]; /* the canvas of each text and widget */
    struct status_state state;
};

int zmk_widget_screen_init(struct zmk_widget_screen *widget, lv_obj_t *parent);
lv_obj_t *zmk_widget_screen_obj(struct zmk_widget_screen *widget);
