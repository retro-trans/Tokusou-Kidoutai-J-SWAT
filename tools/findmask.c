/* Find a 1-bit label in an RGB picture.  gcc -O2 -shared -o findmask.dll findmask.c
   ink, bg: byte offsets/3 of the stroke and non-stroke pixels inside the label box (bg shuffled). Match = every ink pixel within `tol` of the
   first one, and at most `miss` background pixels that close to it. Returns y*w+x of the first match or -1. */
#include <stdint.h>
#include <stdlib.h>
static int near_(const uint8_t *a, const uint8_t *b, int t) { return abs(a[0]-b[0]) < t && abs(a[1]-b[1]) < t && abs(a[2]-b[2]) < t; }
__declspec(dllexport) int find(const uint8_t *p, int w, int h, int lw, int lh, const int32_t *ink, int ni, const int32_t *bg, int nb, int tol, int miss) {
    for (int y = 0; y + lh <= h; y++) for (int x = 0; x + lw <= w; x++) {
        const uint8_t *q = p + 3*(y*w + x), *r = q + 3*ink[0]; int i, bad = 0, n = ni > nb ? ni : nb;
        for (i = 0; i < n; i++) {
            if (i < ni && !near_(q + 3*ink[i], r, tol)) break;
            if (i < nb && near_(q + 3*bg[i], r, tol) && ++bad > miss) break;
        }
        if (i == n) return y*w + x;
    }
    return -1;
}
