#include <string.h>
#include <zephyr/kernel.h>

#include <zephyr/logging/log.h>
LOG_MODULE_DECLARE(zmk, CONFIG_ZMK_LOG_LEVEL);

#include <zmk/event_manager.h>
#include <zmk/events/battery_state_changed.h>
#include <zmk/events/usb_conn_state_changed.h>
#include <zmk/battery.h>
#include <zmk/ble.h>
#include <zmk/display.h>
#include <zmk/usb.h>

#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
#include <zmk/events/ble_active_profile_changed.h>
#include <zmk/events/endpoint_changed.h>
#include <zmk/events/keycode_state_changed.h>
#include <zmk/events/layer_state_changed.h>
#include <zmk/events/wpm_state_changed.h>
#include <zmk/endpoints.h>
#include <zmk/hid.h>
#include <zmk/keymap.h>
#include <zmk/wpm.h>
#else
#include <zmk/events/split_peripheral_status_changed.h>
#include <zmk/split/bluetooth/peripheral.h>
#endif

#include "../widgets/art/art.h"
#include "../widgets/battery/battery.h"
#include "../widgets/keyname/keyname.h"
#include "../widgets/layer/layer.h"
#include "../widgets/output/output.h"
#include "screen.h"
#include "widget.h"
#include "../widgets/wpm/wpm.h"

static sys_slist_t widgets = SYS_SLIST_STATIC_INIT(&widgets);

/* The scratch canvas buffer: big enough for the largest box of the layout. */
static uint8_t
    scratch_buf[LV_CANVAS_BUF_SIZE(LAYOUT_MAX_W, LAYOUT_MAX_H, 8,
                                   LV_DRAW_BUF_STRIDE_ALIGN)] __aligned(LV_DRAW_BUF_ALIGN);

/**
 * Layout
 **/

/* Draw box i in portrait on the scratch canvas, then turn it into the
 * landscape canvas of its box. */
static void draw_box(struct zmk_widget_screen *screen, int i) {
    const struct box *p = &layout[i];

    lv_canvas_set_buffer(screen->scratch, scratch_buf, p->w, p->h, CANVAS_COLOR_FORMAT);
    fill_background(screen->scratch);

    if (p->kind == BOX_TEXT) {
        lv_draw_label_dsc_t label_dsc;
        init_label_dsc(&label_dsc, LVGL_FOREGROUND, p->font, p->align);
        canvas_draw_text(screen->scratch, 0, 0, p->w, &label_dsc, p->text);
    } else {
        p->widget->draw(screen->scratch, p->w, p->h, &screen->state);
    }

    rotate_into(scratch_buf, p->w, p->h, p->buf);
    lv_obj_invalidate(screen->boxes[i]);
}

/* Draw again each widget that shows one of the changed STATE_* parts. */
static void redraw(struct zmk_widget_screen *screen, uint32_t changed) {
    for (int i = 0; i < LAYOUT_COUNT; i++) {
        if (layout[i].kind == BOX_WIDGET && (layout[i].widget->redraw_on & changed)) {
            draw_box(screen, i);
        }
    }
}

/* The timer of a widget with a period_ms. */
static void redraw_on_timer(lv_timer_t *timer) {
    const struct box *p = lv_timer_get_user_data(timer);
    struct zmk_widget_screen *screen;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, screen, node) { draw_box(screen, p - layout); }
}

static void create_layout(struct zmk_widget_screen *screen) {
    screen->scratch = lv_canvas_create(screen->obj);
    lv_obj_add_flag(screen->scratch, LV_OBJ_FLAG_HIDDEN);

    for (int i = 0; i < LAYOUT_COUNT; i++) {
        const struct box *p = &layout[i];

        if (p->kind == BOX_ART) {
            art_create(screen->obj, p);
            continue;
        }

        /* The landscape canvas: portrait row y is landscape column 159 - y. */
        screen->boxes[i] = lv_canvas_create(screen->obj);
        lv_canvas_set_buffer(screen->boxes[i], p->buf, p->h, p->w, CANVAS_COLOR_FORMAT);
        lv_obj_set_pos(screen->boxes[i], SCREEN_HEIGHT - p->y - p->h, p->x);
        draw_box(screen, i);

        if (p->kind == BOX_WIDGET && p->widget->period_ms > 0) {
            lv_timer_create(redraw_on_timer, p->widget->period_ms, (void *)p);
        }
    }
}

/**
 * Battery status
 **/

static void set_battery_status(struct zmk_widget_screen *widget,
                               struct battery_status_state state) {
#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
    widget->state.charging = state.usb_present;
#endif /* IS_ENABLED(CONFIG_USB_DEVICE_STACK) */
    widget->state.battery = state.level;

    redraw(widget, STATE_BATTERY);
}

static void battery_status_update_cb(struct battery_status_state state) {
    struct zmk_widget_screen *widget;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, widget, node) { set_battery_status(widget, state); }
}

static struct battery_status_state battery_status_get_state(const zmk_event_t *eh) {
    const struct zmk_battery_state_changed *ev = as_zmk_battery_state_changed(eh);

    return (struct battery_status_state){
        .level = (ev != NULL) ? ev->state_of_charge : zmk_battery_state_of_charge(),
#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
        .usb_present = zmk_usb_is_powered(),
#endif /* IS_ENABLED(CONFIG_USB_DEVICE_STACK) */
    };
}

ZMK_DISPLAY_WIDGET_LISTENER(widget_battery_status, struct battery_status_state,
                            battery_status_update_cb, battery_status_get_state);

ZMK_SUBSCRIPTION(widget_battery_status, zmk_battery_state_changed);
#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
ZMK_SUBSCRIPTION(widget_battery_status, zmk_usb_conn_state_changed);
#endif /* IS_ENABLED(CONFIG_USB_DEVICE_STACK) */

#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)

/**
 * Layer status
 **/

static void set_layer_status(struct zmk_widget_screen *widget, struct layer_status_state state) {
    widget->state.layer_index = state.index;
    widget->state.layer_label = state.label;

    redraw(widget, STATE_LAYER);
}

static void layer_status_update_cb(struct layer_status_state state) {
    struct zmk_widget_screen *widget;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, widget, node) { set_layer_status(widget, state); }
}

static struct layer_status_state layer_status_get_state(const zmk_event_t *eh) {
    uint8_t index = zmk_keymap_highest_layer_active();
    return (struct layer_status_state){.index = index, .label = zmk_keymap_layer_name(index)};
}

ZMK_DISPLAY_WIDGET_LISTENER(widget_layer_status, struct layer_status_state, layer_status_update_cb,
                            layer_status_get_state)

ZMK_SUBSCRIPTION(widget_layer_status, zmk_layer_state_changed);

/**
 * Output status
 **/

static void set_output_status(struct zmk_widget_screen *widget,
                              const struct output_status_state *state) {
    widget->state.selected_endpoint = state->selected_endpoint;
    widget->state.active_profile_index = state->active_profile_index;
    widget->state.active_profile_connected = state->active_profile_connected;
    widget->state.active_profile_bonded = state->active_profile_bonded;

    redraw(widget, STATE_OUTPUT);
}

static void output_status_update_cb(struct output_status_state state) {
    struct zmk_widget_screen *widget;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, widget, node) { set_output_status(widget, &state); }
}

static struct output_status_state output_status_get_state(const zmk_event_t *_eh) {
    return (struct output_status_state){
        .selected_endpoint = zmk_endpoint_get_selected(),
        .active_profile_index = zmk_ble_active_profile_index(),
        .active_profile_connected = zmk_ble_active_profile_is_connected(),
        .active_profile_bonded = !zmk_ble_active_profile_is_open(),
    };
}

ZMK_DISPLAY_WIDGET_LISTENER(widget_output_status, struct output_status_state,
                            output_status_update_cb, output_status_get_state)
ZMK_SUBSCRIPTION(widget_output_status, zmk_endpoint_changed);

#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
ZMK_SUBSCRIPTION(widget_output_status, zmk_usb_conn_state_changed);
#endif
#if defined(CONFIG_ZMK_BLE)
ZMK_SUBSCRIPTION(widget_output_status, zmk_ble_active_profile_changed);
#endif

/**
 * WPM status
 **/

static void set_wpm_status(struct zmk_widget_screen *widget, struct wpm_status_state state) {
    const size_t n = ARRAY_SIZE(widget->state.wpm);
    memmove(widget->state.wpm, widget->state.wpm + 1, n - 1);
    widget->state.wpm[n - 1] = state.wpm;

    redraw(widget, STATE_WPM);
}

static void wpm_status_update_cb(struct wpm_status_state state) {
    struct zmk_widget_screen *widget;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, widget, node) { set_wpm_status(widget, state); }
}

struct wpm_status_state wpm_status_get_state(const zmk_event_t *eh) {
    return (struct wpm_status_state){.wpm = zmk_wpm_get_state()};
};

ZMK_DISPLAY_WIDGET_LISTENER(widget_wpm_status, struct wpm_status_state, wpm_status_update_cb,
                            wpm_status_get_state)
ZMK_SUBSCRIPTION(widget_wpm_status, zmk_wpm_state_changed);

/**
 * Key status
 **/

static void set_key_status(struct zmk_widget_screen *widget, const struct key_status_state *state) {
    if (strcmp(widget->state.key_label, state->label) == 0) {
        return;
    }
    strncpy(widget->state.key_label, state->label, sizeof(widget->state.key_label) - 1);

    redraw(widget, STATE_KEY);
}

static void key_status_update_cb(struct key_status_state state) {
    struct zmk_widget_screen *widget;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, widget, node) { set_key_status(widget, &state); }
}

/*
 * The listener stores only the newest state, so a release that follows a press
 * quickly would hide the press. Keep the label of the last press and return it
 * for releases too.
 */
static struct key_status_state key_status_get_state(const zmk_event_t *eh) {
    static struct key_status_state last;
    const struct zmk_keycode_state_changed *ev = as_zmk_keycode_state_changed(eh);

    if (ev != NULL && ev->state) {
        uint8_t mods =
            ev->implicit_modifiers | ev->explicit_modifiers | zmk_hid_get_explicit_mods();
        key_label_from_usage(last.label, sizeof(last.label), ev->usage_page, ev->keycode, mods);
    }
    return last;
}

ZMK_DISPLAY_WIDGET_LISTENER(widget_key_status, struct key_status_state, key_status_update_cb,
                            key_status_get_state)
ZMK_SUBSCRIPTION(widget_key_status, zmk_keycode_state_changed);

#else /* the peripheral */

/**
 * Peripheral status
 **/

static struct peripheral_status_state peripheral_status_get_state(const zmk_event_t *_eh) {
    return (struct peripheral_status_state){.connected = zmk_split_bt_peripheral_is_connected()};
}

static void set_connection_status(struct zmk_widget_screen *widget,
                                  struct peripheral_status_state state) {
    widget->state.connected = state.connected;

    redraw(widget, STATE_OUTPUT);
}

static void peripheral_status_update_cb(struct peripheral_status_state state) {
    struct zmk_widget_screen *widget;
    SYS_SLIST_FOR_EACH_CONTAINER(&widgets, widget, node) { set_connection_status(widget, state); }
}

ZMK_DISPLAY_WIDGET_LISTENER(widget_peripheral_status, struct peripheral_status_state,
                            peripheral_status_update_cb, peripheral_status_get_state)
ZMK_SUBSCRIPTION(widget_peripheral_status, zmk_split_peripheral_status_changed);

#endif

/**
 * Initialization
 **/

int zmk_widget_screen_init(struct zmk_widget_screen *widget, lv_obj_t *parent) {
    widget->obj = lv_obj_create(parent);
    lv_obj_set_size(widget->obj, SCREEN_HEIGHT, SCREEN_WIDTH);
    lv_obj_set_style_bg_color(widget->obj, LVGL_BACKGROUND, LV_PART_MAIN);
    lv_obj_set_style_bg_opa(widget->obj, LV_OPA_COVER, LV_PART_MAIN);

    create_layout(widget);

    sys_slist_append(&widgets, &widget->node);
    widget_battery_status_init();
#if !IS_ENABLED(CONFIG_ZMK_SPLIT) || IS_ENABLED(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
    widget_layer_status_init();
    widget_output_status_init();
    widget_wpm_status_init();
    widget_key_status_init();
#else
    widget_peripheral_status_init();
#endif

    return 0;
}

lv_obj_t *zmk_widget_screen_obj(struct zmk_widget_screen *widget) { return widget->obj; }
