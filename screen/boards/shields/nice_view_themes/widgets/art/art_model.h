#pragma once

#include <string.h>

#include "art_codec.h"

/* The model that the decoder (art_codec.c) and the packer (tools/art_pack.c)
 * share. Include it after a definition of
 *
 *     static int code_bit(struct art_coder *coder, uint16_t *prob, int bit);
 *
 * which codes one bit with the probability *prob: the packer writes bit, and
 * the decoder ignores it and returns the bit that it reads. */

#define ART_PROB_INIT 2048

static void art_model_start(struct art_coder *coder, const struct art_size *size) {
    for (size_t i = 0; i < ART_CONTEXTS_CHANGED; i++) {
        coder->prob_changed[i] = ART_PROB_INIT;
    }
    for (size_t i = 0; i < ART_CONTEXTS_PIXEL; i++) {
        coder->prob_pixel[i] = ART_PROB_INIT;
    }
    for (size_t i = 0; i < ART_CONTEXTS_FIRST; i++) {
        coder->prob_first[i] = ART_PROB_INIT;
    }
    memset(coder->changed, 0, 2 * size->stride * size->h);
    coder->first = true;
}

static inline int art_pixel(const uint8_t *frame, const struct art_size *size, int x, int y) {
    if (x < 0 || y < 0 || x >= size->w || y >= size->h) {
        return 0;
    }
    return (frame[y * size->stride + (x >> 3)] >> (7 - (x & 7))) & 1;
}

/* Code the 8 pixels of byte i, at (x, y). Each pixel is predicted from its
 * neighbors, with those 4 px away for the dither pattern, and from the pixels
 * around its place in the frame before. */
static void art_code_pixels(struct art_coder *coder, uint8_t *frame, const uint8_t *want,
                            const struct art_size *size, size_t i, int x, int y, int old_left) {
    const int old = frame[i];

    frame[i] = 0;
    for (int bit = 7; bit >= 0 && x < size->w; bit--, x++) {
        const int old_here = (old >> bit) & 1;
        const int old_right = bit > 0 ? (old >> (bit - 1)) & 1 : art_pixel(frame, size, x + 1, y);
        unsigned int context =
            art_pixel(frame, size, x - 1, y) | art_pixel(frame, size, x - 2, y) << 1 |
            art_pixel(frame, size, x - 4, y) << 2 | art_pixel(frame, size, x, y - 1) << 3 |
            art_pixel(frame, size, x - 1, y - 1) << 4 | art_pixel(frame, size, x + 1, y - 1) << 5 |
            art_pixel(frame, size, x, y - 2) << 6 | art_pixel(frame, size, x, y - 4) << 7;
        uint16_t *prob;

        if (coder->first) {
            context |= art_pixel(frame, size, x - 3, y) << 8 |
                       art_pixel(frame, size, x + 2, y - 1) << 9 |
                       art_pixel(frame, size, x - 2, y - 1) << 10;
            prob = &coder->prob_first[context];
        } else {
            context |= old_here << 8 | old_right << 9 | art_pixel(frame, size, x, y + 1) << 10 |
                       old_left << 11;
            prob = &coder->prob_pixel[context];
        }
        frame[i] |= code_bit(coder, prob, want ? (want[i] >> bit) & 1 : 0) << bit;
        old_left = old_here;
    }
}

/* Code one frame. frame holds the frame before and becomes the new one. want is
 * the new frame for the packer, and NULL for the decoder. */
static void art_model_frame(struct art_coder *coder, uint8_t *frame, const uint8_t *want,
                            const struct art_size *size) {
    const size_t stride = size->stride;
    const size_t count = stride * size->h;
    uint8_t *changed = coder->changed, *before = coder->changed + count;

    if (coder->first) {
        memset(frame, 0, count);
    }
    memcpy(before, changed, count);

    for (size_t y = 0, i = 0; y < size->h; y++) {
        int old_left = 0;

        for (size_t b = 0; b < stride; b++, i++) {
            const uint8_t old = frame[i];

            if (!coder->first) {
                const unsigned int context =
                    (b > 0 ? changed[i - 1] : 0) | (y > 0 ? changed[i - stride] : 0) << 1 |
                    (y > 0 && b + 1 < stride ? changed[i - stride + 1] : 0) << 2 | before[i] << 3 |
                    (y > 3 ? changed[i - 4 * stride] : 0) << 4 | (old == 0x00 || old == 0xff) << 5;

                changed[i] =
                    code_bit(coder, &coder->prob_changed[context], want ? want[i] != old : 0);
            }
            if (coder->first || changed[i]) {
                art_code_pixels(coder, frame, want, size, i, b * 8, y, old_left);
            }
            old_left = old & 1;
        }
    }
    coder->first = false;
}
