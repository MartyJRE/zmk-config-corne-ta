/* Packs frames for art_codec.c: reads raw frames from stdin and writes to
 * stdout, for each frame, its packed size (4 bytes, little endian) and its
 * packed bytes. gen_assets.py compiles and runs it. Every frame is decoded
 * again as a check.
 *
 * Usage: art_pack <bytes per frame> <bytes per line> */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "art_codec.h"

static size_t pack(const uint8_t *diff, size_t size, uint8_t *out) {
    size_t i = 0, o = 0;

    while (i < size) {
        size_t n = 0;

        while (i + n < size && n < 128 && diff[i + n] == 0) {
            n++;
        }
        if (n > 0) {
            out[o++] = n - 1;
            i += n;
            continue;
        }
        /* A single zero byte is cheaper inside the literal run. */
        while (i + n < size && n < 128 &&
               (diff[i + n] != 0 || (i + n + 1 < size && diff[i + n + 1] != 0))) {
            n++;
        }
        out[o++] = 0x80 | (n - 1);
        memcpy(out + o, diff + i, n);
        o += n;
        i += n;
    }
    return o;
}

int main(int argc, char **argv) {
    const size_t size = argc == 3 ? strtoul(argv[1], NULL, 10) : 0;
    const size_t stride = argc == 3 ? strtoul(argv[2], NULL, 10) : 0;

    if (size == 0 || stride == 0) {
        fprintf(stderr, "usage: art_pack <bytes per frame> <bytes per line>\n");
        return 2;
    }

    uint8_t *frame = malloc(size), *prev = malloc(size), *diff = malloc(size);
    uint8_t *out = malloc(2 * size), *check = malloc(size);

    if (!frame || !prev || !diff || !out || !check) {
        return 1;
    }
    for (int first = 1; fread(frame, 1, size, stdin) == size; first = 0) {
        for (size_t i = 0; i < size; i++) {
            diff[i] = frame[i] ^ (!first ? prev[i] : i >= 4 * stride ? frame[i - 4 * stride] : 0);
        }
        const size_t n = pack(diff, size, out);

        if (art_decode(out, check, size, stride, first) != n || memcmp(check, frame, size) != 0) {
            fprintf(stderr, "art_pack: a frame does not decode to itself\n");
            return 1;
        }
        const uint8_t head[4] = {n, n >> 8, n >> 16, n >> 24};
        fwrite(head, 1, sizeof(head), stdout);
        fwrite(out, 1, n, stdout);
        memcpy(prev, frame, size);
    }
    return 0;
}
