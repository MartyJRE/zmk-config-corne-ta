#include <math.h>
#include <stdio.h>
#include <zephyr/kernel.h>
#include "wpm.h"
#include "widget.h"

#define WPM_POINTS 10
#define NEEDLE_INNER 13 /* px from the pivot to the start of the needle, as in gen_assets.py */

/* The top of the scale of the chart and the gauge: with
 * CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE it is
 * CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE_MAX, else the highest of the last
 * WPM_POINTS values. 100 if that is 0. */
static int wpm_top(const struct status_state *state) {
    int top = 0;
#if IS_ENABLED(CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE)
    top = CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE_MAX;
#else
    for (int i = 0; i < WPM_POINTS; i++) {
        top = MAX(top, state->wpm[i]);
    }
#endif
    return top > 0 ? top : 100;
}

/* The grid, and a line through the last WPM_POINTS values. The line uses the
 * full box: from x 0 to w - 1, and from y h - 2 up to y 1. With a fixed range
 * the scale starts at 0, else the chart scales from the lowest to the highest
 * value. */
static void draw_wpm_chart(lv_obj_t *canvas, int32_t w, int32_t h,
                           const struct status_state *state) {
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);
    canvas_draw_img(canvas, 0, 1, &wpm_grid, &img_dsc);

    const int32_t base = h - 2;
    const int32_t height = h - 3;
    const int max = wpm_top(state);
    int min = 0;
#if !IS_ENABLED(CONFIG_NICE_VIEW_THEMES_WPM_FIXED_RANGE)
    min = max;
    for (int i = 0; i < WPM_POINTS; i++) {
        min = MIN(min, state->wpm[i]);
    }
#endif
    const int range = MAX(max - min, 1);

    lv_point_t points[WPM_POINTS];
    for (int i = 0; i < WPM_POINTS; i++) {
        const int value = CLAMP(state->wpm[i], min, max);
        points[i].x = i * (w - 1) / (WPM_POINTS - 1);
        points[i].y = base - (value - min) * height / range;
    }

    lv_draw_line_dsc_t line_dsc;
    init_line_dsc(&line_dsc, LVGL_FOREGROUND, 2);
    canvas_draw_line(canvas, points, WPM_POINTS, &line_dsc);
}

static int32_t round_px(float v) { return (int32_t)(v < 0 ? v - 0.5f : v + 0.5f); }

/* The gauge icon, centered in the box, and a needle for the newest value: from
 * 45 degrees left of up (0) to 45 degrees right of up (the top of the scale).
 * The icon is the sweep of the needle: the pivot is below the middle column of
 * the icon, and the tip touches the top row (straight up) and the left and
 * right edges (at the ends of the scale). */
static void draw_wpm_gauge(lv_obj_t *canvas, int32_t w, int32_t h,
                           const struct status_state *state) {
    const int32_t x = (w - wpm_gauge.header.w) / 2;
    const int32_t y = (h - wpm_gauge.header.h) / 2;
    lv_draw_image_dsc_t img_dsc;
    lv_draw_image_dsc_init(&img_dsc);
    canvas_draw_img(canvas, x, y, &wpm_gauge, &img_dsc);

    const float outer = (wpm_gauge.header.w / 2) * 1.41421356f;
    const int32_t pivot_x = x + wpm_gauge.header.w / 2;
    const int32_t pivot_y = y + round_px(outer);
    const int top = wpm_top(state);
    const int value = MIN(state->wpm[WPM_POINTS - 1], top);
    const float angle = 3.14159265f * (1.25f + 0.5f * value / top);
    const float dx = cosf(angle);
    const float dy = sinf(angle);

    lv_point_t points[2] = {
        {pivot_x + round_px(NEEDLE_INNER * dx), pivot_y + round_px(NEEDLE_INNER * dy)},
        {pivot_x + round_px(outer * dx), pivot_y + round_px(outer * dy)},
    };
    lv_draw_line_dsc_t line_dsc;
    init_line_dsc(&line_dsc, LVGL_FOREGROUND, 1);
    canvas_draw_line(canvas, points, 2, &line_dsc);
}

/* The newest WPM value, right-aligned in the box. */
static void draw_wpm(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, screen_font, LV_TEXT_ALIGN_RIGHT);

    char text[6] = {};
    snprintf(text, sizeof(text), "%d", state->wpm[WPM_POINTS - 1]);
    canvas_draw_text(canvas, 0, 0, w, &label_dsc, text);
}

WIDGET_DEFINE(wpm_chart, draw_wpm_chart, STATE_WPM, 0);
WIDGET_DEFINE(wpm_gauge, draw_wpm_gauge, STATE_WPM, 0);
WIDGET_DEFINE(wpm, draw_wpm, STATE_WPM, 0);
