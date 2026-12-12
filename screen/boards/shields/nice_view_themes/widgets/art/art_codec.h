#pragma once

#include <stddef.h>
#include <stdint.h>

/* Frames of 1 bit per pixel, each stored as its difference from the frame
 * before it. The first frame of a scene is stored as the difference from its
 * own rows 4 lines up, because the dither pattern repeats every 4 lines.
 *
 * The difference is a list of runs: 0x00-0x7f is n + 1 zero bytes, and
 * 0x80-0xff is (n & 0x7f) + 1 bytes that follow. */

/* Turn frame, which holds the frame before (any content if first), into the
 * next frame. Returns the number of bytes read from data. */
size_t art_decode(const uint8_t *data, uint8_t *frame, size_t size, size_t stride, int first);
