#include <stdio.h>
#include <string.h>
#include <zephyr/kernel.h>
#include <dt-bindings/zmk/hid_usage_pages.h>
#include <dt-bindings/zmk/modifiers.h>
#include "keyname.h"
#include "widget.h"

#define MODS_CTRL (MOD_LCTL | MOD_RCTL)
#define MODS_SHIFT (MOD_LSFT | MOD_RSFT)
#define MODS_ALT (MOD_LALT | MOD_RALT)
#define MODS_GUI (MOD_LGUI | MOD_RGUI)

/* Keyboard page 0x1E-0x27 (digits) and 0x2D-0x38 (punctuation), without and with shift. */
static const char digits[] = "1234567890";
static const char digits_shifted[] = "!@#$%^&*()";
static const char punct[] = "-=[]\\#;'`,./";
static const char punct_shifted[] = "_+{}|~:\"~<>?";

static const char *keyboard_name(uint32_t id) {
    switch (id) {
    case 0x28: return "enter";
    case 0x29: return "esc";
    case 0x2A: return "bspc";
    case 0x2B: return "tab";
    case 0x2C: return "space";
    case 0x39: return "caps";
    case 0x46: return "pscr";
    case 0x47: return "scrlk";
    case 0x48: return "pause";
    case 0x49: return "ins";
    case 0x4A: return "home";
    case 0x4B: return "pgup";
    case 0x4C: return "del";
    case 0x4D: return "end";
    case 0x4E: return "pgdn";
    case 0x4F: return "right";
    case 0x50: return "left";
    case 0x51: return "down";
    case 0x52: return "up";
    case 0x53: return "numlk";
    case 0x54: return "kp/";
    case 0x55: return "kp*";
    case 0x56: return "kp-";
    case 0x57: return "kp+";
    case 0x58: return "kpent";
    case 0x63: return "kp.";
    case 0x65: return "menu";
    case 0x7F: return "mute";
    case 0x80: return "vol+";
    case 0x81: return "vol-";
    case 0xE0:
    case 0xE4: return "ctrl";
    case 0xE1:
    case 0xE5: return "shift";
    case 0xE2:
    case 0xE6: return "alt";
    case 0xE3:
    case 0xE7: return "gui";
    default: return NULL;
    }
}

static const char *consumer_name(uint32_t id) {
    switch (id) {
    case 0x6F: return "bri+";
    case 0x70: return "bri-";
    case 0xB5: return "next";
    case 0xB6: return "prev";
    case 0xB7: return "stop";
    case 0xB8: return "eject";
    case 0xCD: return "play";
    case 0xE2: return "mute";
    case 0xE9: return "vol+";
    case 0xEA: return "vol-";
    default: return NULL;
    }
}

/* Write the key without modifiers into base. Return true if shift is part of the label. */
static bool keyboard_base(char *base, size_t len, uint32_t id, uint8_t mods) {
    bool shift = mods & MODS_SHIFT;
    const char *name;

    if (id >= 0x04 && id <= 0x1D) {
        /* Letters: uppercase with shift as the only modifier, else lowercase. */
        bool shift_only = shift && (mods & ~MODS_SHIFT) == 0;
        char c = (shift_only ? 'A' : 'a') + (id - 0x04);
        snprintf(base, len, "%c", c);
        return shift_only;
    }
    if (id >= 0x1E && id <= 0x27) {
        snprintf(base, len, "%c", (shift ? digits_shifted : digits)[id - 0x1E]);
        return shift;
    }
    if (id >= 0x2D && id <= 0x38) {
        snprintf(base, len, "%c", (shift ? punct_shifted : punct)[id - 0x2D]);
        return shift;
    }
    if (id >= 0x3A && id <= 0x45) {
        snprintf(base, len, "f%d", (int)(id - 0x3A + 1));
        return false;
    }
    if (id >= 0x68 && id <= 0x73) {
        snprintf(base, len, "f%d", (int)(id - 0x68 + 13));
        return false;
    }
    if (id >= 0x59 && id <= 0x62) {
        snprintf(base, len, "kp%c", digits[id - 0x59]);
        return false;
    }
    name = keyboard_name(id);
    if (name != NULL) {
        snprintf(base, len, "%s", name);
    } else {
        snprintf(base, len, "k%02x", (unsigned int)id);
    }
    return false;
}

void key_label_from_usage(char *buf, size_t len, uint16_t page, uint32_t id, uint8_t mods) {
    char base[KEY_LABEL_LEN] = {};
    bool shift_in_base = false;

    if (page == HID_USAGE_KEY && id >= 0xE0 && id <= 0xE7) {
        /* A modifier key alone: show its name only. */
        snprintf(buf, len, "%s", keyboard_name(id));
        return;
    }

    if (page == HID_USAGE_KEY) {
        shift_in_base = keyboard_base(base, sizeof(base), id, mods);
    } else if (page == HID_USAGE_CONSUMER) {
        const char *name = consumer_name(id);
        if (name != NULL) {
            snprintf(base, sizeof(base), "%s", name);
        } else {
            snprintf(base, sizeof(base), "c%03x", (unsigned int)id);
        }
    } else {
        snprintf(base, sizeof(base), "%x:%x", page, (unsigned int)id);
    }

    char prefix[6] = {};
    int n = 0;
    if (mods & MODS_CTRL) {
        prefix[n++] = 'c';
    }
    if (mods & MODS_ALT) {
        prefix[n++] = 'a';
    }
    if ((mods & MODS_SHIFT) && !shift_in_base) {
        prefix[n++] = 's';
    }
    if (mods & MODS_GUI) {
        prefix[n++] = 'g';
    }

    if (n > 0) {
        snprintf(buf, len, "%s+%s", prefix, base);
    } else {
        snprintf(buf, len, "%s", base);
    }
}

/* The name of the last key, centered in the box. */
static void draw_keyname(lv_obj_t *canvas, int32_t w, int32_t h, const struct status_state *state) {
    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, screen_font, LV_TEXT_ALIGN_CENTER);
    canvas_draw_text(canvas, 0, 0, w, &label_dsc, state->key_label);
}

#define MODS_LINE_H 8 /* px, as in tools/gen_assets.py */

static const char *mod_name(char mod) {
    switch (mod) {
    case 'c': return "CTRL";
    case 'a': return "ALT";
    case 's': return "SHIFT";
    case 'g': return "CMD";
    default: return NULL;
    }
}

/* The name of the last key, with its modifiers in full on a small line above it. */
static void draw_keyname_lines(lv_obj_t *canvas, int32_t w, int32_t h,
                               const struct status_state *state) {
    const char *key = state->key_label;
    const char *plus = strchr(key, '+');
    char mods[sizeof("CTRL ALT SHIFT CMD")] = {};

    /* A + with nothing after it belongs to the key: "+" or "vol+". */
    if (plus != NULL && plus != key && plus[1] != '\0') {
        for (const char *c = key; c < plus; c++) {
            const char *name = mod_name(*c);
            if (name != NULL) {
                strcat(mods, mods[0] != '\0' ? " " : "");
                strcat(mods, name);
            }
        }
        key = plus + 1;
    }

    lv_draw_label_dsc_t label_dsc;
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, &font_tiny, LV_TEXT_ALIGN_CENTER);
    canvas_draw_text(canvas, 0, 0, w, &label_dsc, mods);
    init_label_dsc(&label_dsc, LVGL_FOREGROUND, screen_font, LV_TEXT_ALIGN_CENTER);
    canvas_draw_text(canvas, 0, MODS_LINE_H, w, &label_dsc, key);
}

WIDGET_DEFINE(keyname, draw_keyname, STATE_KEY, 0);
WIDGET_DEFINE(keyname_lines, draw_keyname_lines, STATE_KEY, 0);
