#include "art_codec.h"

static inline int code_bit(struct art_coder *coder, uint16_t *prob, int bit) {
    const uint32_t bound = (coder->range >> 12) * *prob;

    (void)bit;
    if (coder->code < bound) {
        coder->range = bound;
        *prob += (4096 - *prob) >> 4;
        bit = 0;
    } else {
        coder->code -= bound;
        coder->range -= bound;
        *prob -= *prob >> 4;
        bit = 1;
    }
    while (coder->range < (1u << 24)) {
        coder->range <<= 8;
        coder->code = coder->code << 8 | *coder->in++;
    }
    return bit;
}

#include "art_model.h"

void art_decode_start(struct art_coder *coder, const uint8_t *data, const struct art_size *size) {
    art_model_start(coder, size);
    coder->in = data;
    coder->range = 0xffffffff;
    coder->code = 0;
    for (int i = 0; i < 4; i++) {
        coder->code = coder->code << 8 | *coder->in++;
    }
}

void art_decode_frame(struct art_coder *coder, uint8_t *frame, const struct art_size *size) {
    art_model_frame(coder, frame, NULL, size);
}
