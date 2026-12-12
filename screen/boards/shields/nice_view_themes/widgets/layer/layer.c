#include <ctype.h>
#include <stdio.h>
#include <string.h>
#include <zephyr/kernel.h>
#include "layer.h"
#include "widget.h"

#define LAYER_TEXT_LEN 10

/* The name of the highest active layer. A layer with no name shows its number. */
static void layer_text(char *text, const struct status_state *state) {
    if (state->layer_label == NULL) {
        snprintf(text, LAYER_TEXT_LEN, "layer %i", state->layer_index);
    } else {
        strncpy(text, state->layer_label, LAYER_TEXT_LEN - 1);
    }
}

/* The name with each letter through to_case, centered in the box. */
static void draw_layer_name(lv_obj_t *canvas, int32_t w, const struct status_state *state,
                            int (*to_case)(int)) {
    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, screen_font, LV_TEXT_ALIGN_CENTER);

    char text[LAYER_TEXT_LEN] = {};
    layer_text(text, state);
    for (char *c = text; *c != '\0'; c++) {
        *c = to_case(*c);
    }

    canvas_draw_text(canvas, 0, 0, w, &label_dsc, text);
}

static void draw_layer(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    draw_layer_name(canvas, w, state, tolower);
}

static void draw_layer_upper(lv_obj_t *canvas, int32_t w, int32_t h,
                             const struct status_state *state) {
    draw_layer_name(canvas, w, state, toupper);
}

/* The name in double size, or in the font of the theme if it is too wide. */
static void draw_layer_big(lv_obj_t *canvas, int32_t w, int32_t h,
                           const struct status_state *state) {
    char text[LAYER_TEXT_LEN] = {};
    layer_text(text, state);

    const lv_font_t *font = &font_alkhemikal_2x;
    lv_point_t size;
    lv_text_get_size(&size, text, font, 0, 0, LV_COORD_MAX, LV_TEXT_FLAG_NONE);
    if (size.x > w) {
        font = screen_font;
    }

    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, font, LV_TEXT_ALIGN_CENTER);
    canvas_draw_text(canvas, 0, (h - font->line_height) / 2, w, &label_dsc, text);
}

WIDGET_DEFINE(layer, draw_layer, STATE_LAYER, 0);
WIDGET_DEFINE(layer_upper, draw_layer_upper, STATE_LAYER, 0);
WIDGET_DEFINE(layer_big, draw_layer_big, STATE_LAYER, 0);
