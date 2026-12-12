/* Packs the frames of one art file for art_codec.c: reads raw frames from stdin
 * and writes the packed stream to stdout. gen_assets.py compiles and runs it.
 * The stream is decoded again as a check.
 *
 * Usage: art_pack <width in px> <height> */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "art_codec.h"

/* The range encoder of LZMA: cache and pending hold bytes that a carry can still change. */
static struct {
    uint64_t low;
    uint32_t range;
    uint8_t cache;
    size_t pending;
    uint8_t *out;
    size_t len, cap;
} enc;

static void put_byte(uint8_t byte) {
    if (enc.len == enc.cap) {
        enc.cap = enc.cap ? 2 * enc.cap : 4096;
        enc.out = realloc(enc.out, enc.cap);
        if (enc.out == NULL) {
            exit(1);
        }
    }
    enc.out[enc.len++] = byte;
}

static void shift_low(void) {
    if (enc.low < 0xff000000u || enc.low > 0xffffffffu) {
        const uint8_t carry = enc.low >> 32;

        for (uint8_t byte = enc.cache; enc.pending > 0; enc.pending--, byte = 0xff) {
            put_byte(byte + carry);
        }
        enc.cache = enc.low >> 24;
    }
    enc.pending++;
    enc.low = (enc.low & 0x00ffffff) << 8;
}

static int code_bit(struct art_coder *coder, uint16_t *prob, int bit) {
    const uint32_t bound = (enc.range >> 12) * *prob;

    (void)coder;
    if (bit == 0) {
        enc.range = bound;
        *prob += (4096 - *prob) >> 4;
    } else {
        enc.low += bound;
        enc.range -= bound;
        *prob -= *prob >> 4;
    }
    while (enc.range < (1u << 24)) {
        enc.range <<= 8;
        shift_low();
    }
    return bit;
}

#include "art_model.h"

int main(int argc, char **argv) {
    struct art_size size = {0};

    if (argc == 3) {
        size.w = atoi(argv[1]);
        size.h = atoi(argv[2]);
        size.stride = (size.w + 7) / 8;
    }
    if (size.w == 0 || size.h == 0) {
        fprintf(stderr, "usage: art_pack <width in px> <height>\n");
        return 2;
    }

    const size_t bytes = size.stride * size.h;
    static struct art_coder coder;
    uint8_t *frames = NULL, *frame = malloc(bytes);
    size_t count = 0;

    coder.changed = malloc(2 * bytes);
    if (frame == NULL || coder.changed == NULL) {
        return 1;
    }
    for (;; count++) {
        frames = realloc(frames, (count + 1) * bytes);
        if (frames == NULL) {
            return 1;
        }
        if (fread(frames + count * bytes, 1, bytes, stdin) != bytes) {
            break;
        }
    }

    enc.range = 0xffffffff;
    enc.pending = 1;
    art_model_start(&coder, &size);
    for (size_t i = 0; i < count; i++) {
        art_model_frame(&coder, frame, frames + i * bytes, &size);
    }
    for (int i = 0; i < 5; i++) {
        shift_low();
    }

    /* The first byte of the encoder is always 0. */
    const uint8_t *packed = enc.out + 1;

    art_decode_start(&coder, packed, &size);
    for (size_t i = 0; i < count; i++) {
        art_decode_frame(&coder, frame, &size);
        if (memcmp(frame, frames + i * bytes, bytes) != 0) {
            fprintf(stderr, "art_pack: frame %zu does not decode to itself\n", i);
            return 1;
        }
    }
    fwrite(packed, 1, enc.len - 1, stdout);
    return 0;
}
