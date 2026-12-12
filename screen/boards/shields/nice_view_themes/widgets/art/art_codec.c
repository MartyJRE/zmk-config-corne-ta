#include "art_codec.h"

size_t art_decode(const uint8_t *data, uint8_t *frame, size_t size, size_t stride, int first) {
    const uint8_t *in = data;
    const size_t up = 4 * stride;
    size_t i = 0;

    while (i < size) {
        const uint8_t token = *in++;
        const int literal = token & 0x80;

        for (size_t n = (token & 0x7f) + 1; n > 0 && i < size; n--, i++) {
            const uint8_t base = !first ? frame[i] : i >= up ? frame[i - up] : 0;
            frame[i] = base ^ (literal ? *in++ : 0);
        }
    }
    return in - data;
}
