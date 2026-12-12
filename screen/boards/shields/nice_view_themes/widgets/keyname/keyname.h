#pragma once

#include <lvgl.h>
#include "util.h"

struct key_status_state {
    char label[KEY_LABEL_LEN];
};

/* Write a short display label for a HID usage, for example "a", "!", "G+C" or "VOL+". */
void key_label_from_usage(char *buf, size_t len, uint16_t page, uint32_t id, uint8_t mods);
