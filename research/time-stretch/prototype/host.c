/* Runs the prototype on a file: host <speed> <in.s16 stereo> <out.s16>, in host byte order. */
#include <stdio.h>
#include <stdlib.h>
#include "stretch.h"
static Stretch s;
int main(int argc, char **argv)
{
    uint32_t speed = (uint32_t)(atof(argv[1]) * 65536 + .5);
    FILE *in = fopen(argv[2], "rb"), *out = fopen(argv[3], "wb");
    static int16_t feed[FRAMES * 2], made[HOP * 2];
    unsigned long hops = 0;
    if (argc < 4 || !in || !out) return 1;
    stretch_init(&s);
    for (;; hops++) {
        int n = stretch_wants(&s, speed);
        if (n > FRAMES || (n && fread(feed, 4, n, in) != (size_t)n)) break;
        if (n) stretch_feed(&s, feed, n);
        stretch_hop(&s, speed, made);
        fwrite(made, 4, HOP, out);
    }
    fprintf(stderr, "hops %lu searches %u joins %u\n", hops, s.searches, s.joins);
    return 0;
}
