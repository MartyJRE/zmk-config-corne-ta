#pragma once

#include "widget.h"
#include <lvgl.h>

/* The art widget: show the image of an art box. An image with more than one
 * frame plays if CONFIG_NICE_VIEW_THEMES_ANIMATION is enabled. Its images are
 * in art/, and a box names one with file. A box of a theme with a gallery
 * starts with a random scene and shows the next one after each wake from idle,
 * and after CONFIG_NICE_VIEW_THEMES_GALLERY_MINUTES of use. */
void art_create(lv_obj_t *parent, const struct box *p);
