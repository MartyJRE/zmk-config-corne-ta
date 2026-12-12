#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* The frames of an art file: 1 bit per pixel, packed as one stream by an
 * adaptive range coder (as in LZMA) with the model of art_model.h. A frame
 * builds on the one before it, so the frames decode only in order. */

#define ART_CONTEXTS_CHANGED 64
#define ART_CONTEXTS_PIXEL 4096
#define ART_CONTEXTS_FIRST 2048

struct art_size {
    uint16_t w, h, stride; /* px, lines, bytes per line */
};

struct art_coder {
    const uint8_t *in;
    uint32_t range, code;
    bool first;       /* the next frame is the first one */
    uint8_t *changed; /* 2 bytes for each byte of a frame, from the caller */
    uint16_t prob_changed[ART_CONTEXTS_CHANGED];
    uint16_t prob_pixel[ART_CONTEXTS_PIXEL];
    uint16_t prob_first[ART_CONTEXTS_FIRST];
};

/* Go to the start of data. coder->changed must be set. */
void art_decode_start(struct art_coder *coder, const uint8_t *data, const struct art_size *size);

/* Turn frame, which holds the frame before, into the next one. */
void art_decode_frame(struct art_coder *coder, uint8_t *frame, const struct art_size *size);
