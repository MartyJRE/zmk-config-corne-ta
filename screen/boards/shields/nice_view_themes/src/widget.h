#pragma once

/*
 * A widget draws one kind of live state (the battery level, the WPM chart)
 * into a box. A theme (themes/<theme>.toml) gives the position and the size of
 * each box, and the generator writes them into generated/<theme>/layout.c. A
 * widget does not know where its box is: it draws from (0, 0), the top left of
 * the box, in portrait, and stays inside w x h.
 *
 * To add a widget, make a folder widgets/<name>/ with <name>.c, and give the
 * draw function a name with WIDGET_DEFINE. Its images go in
 * widgets/<name>/assets/: assets.h declares each one as <name>_<file name>.
 * Then put the name in the layout of a theme.
 */

#include <lvgl.h>
#include <zephyr/kernel.h>
#include "util.h"
#include "assets.h"
#include "layout.h"

/* The parts of struct status_state. A listener in screen.c sets one part, and
 * then the widgets that use that part draw again. */
enum status_part {
    STATE_BATTERY = BIT(0), /* battery, charging */
    STATE_OUTPUT = BIT(1),  /* selected_endpoint, the active profile, connected */
    STATE_LAYER = BIT(2),   /* layer_index, layer_label */
    STATE_WPM = BIT(3),     /* wpm */
    STATE_KEY = BIT(4),     /* key_label */
};

struct widget {
    /* Draw the state into canvas, a w x h portrait canvas that is filled with
     * the background color. Use the canvas_draw_* helpers of util.h. */
    void (*draw)(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state);
    /* The STATE_* parts that make the widget draw again. */
    uint32_t redraw_on;
    /* If more than 0, the widget also draws again at this interval in ms, for
     * an animation that the code makes (use lv_tick_get() for the time). */
    uint32_t period_ms;
};

/* Define the widget <name>_widget. The generator finds the name here, so put
 * the macro at the start of a line. */
#define WIDGET_DEFINE(name, draw_fn, redraw_parts, period)                                         \
    const struct widget name##_widget = {                                                          \
        .draw = draw_fn, .redraw_on = redraw_parts, .period_ms = period}

enum box_kind {
    BOX_WIDGET,
    BOX_ART,
    BOX_TEXT,
};

/* The buffer of an art box: a palette of 2 colors and one frame of 1 bit per
 * pixel, turned for the landscape panel. */
#define ART_PALETTE_SIZE 8
#define ART_BUF_SIZE(w, h) (ART_PALETTE_SIZE + DIV_ROUND_UP(h, 8) * (w))

/* A box of the layout of the theme: what it shows, and where in portrait px. */
struct box {
    enum box_kind kind;
    int16_t x, y, w, h;
    const struct widget *widget;   /* BOX_WIDGET */
    const char *text;              /* BOX_TEXT */
    const lv_font_t *font;         /* BOX_TEXT */
    lv_text_align_t align;         /* BOX_TEXT */
    const struct art *const *arts; /* BOX_ART: the scenes that the box shows in turn */
    uint8_t art_count;             /* BOX_ART */
    uint8_t *buf;                  /* the landscape canvas buffer (h x w), or ART_BUF_SIZE(w, h) */
};

/* The boxes of this half, in the order of the theme. */
extern const struct box layout[LAYOUT_COUNT];
