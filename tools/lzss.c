/* LZSS packer for RLZ archives (optimal parse). Build: gcc -O2 -shared -o tools/lzss.dll tools/lzss.c
   Python falls back to a slower greedy packer when the DLL is missing. */
#include <stdlib.h>
#include <string.h>
__declspec(dllexport) int pack(const unsigned char *s, int n, unsigned char *o) {
  int *head = malloc(65536 * 4), *prev = malloc((n + 1) * 4), *ml = calloc(n + 1, 4), *mp = calloc(n + 1, 4), *cost = calloc(n + 2, 4);
  memset(head, -1, 65536 * 4);
  for (int i = 0; i + 2 < n; i++) {
    unsigned h = (s[i] * 2654435761u ^ s[i+1] * 40503u * 257u ^ s[i+2] * 65599u * 31u); h = (h ^ h >> 16) & 65535;
    int best = 0, lim = n - i < 18 ? n - i : 18, t = 1024;
    for (int j = head[h]; j >= 0 && i - j <= 4095 && t--; j = prev[j]) {
      int l = 0; while (l < lim && s[j+l] == s[i+l]) l++;
      if (l > best) { best = l; mp[i] = j; if (l == lim) break; }
    }
    ml[i] = best >= 3 ? best : 0; prev[i] = head[h]; head[h] = i;
  }
  for (int i = n - 1; i >= 0; i--) {
    int c = cost[i+1] + 9, b = 0;
    for (int l = 3; l <= ml[i]; l++) if (cost[i+l] + 17 < c) { c = cost[i+l] + 17; b = l; }
    cost[i] = c; ml[i] = b;
  }
  int q = 0, f = 0, k = 8;
  for (int i = 0; i < n;) {
    if (k == 8) { f = q++; o[f] = 0; k = 0; }
    if (ml[i]) { int p = (0xFEE + mp[i]) & 4095; o[q++] = p; o[q++] = (p >> 4 & 0xF0) | (ml[i] - 3); i += ml[i]; }
    else { o[f] |= 1 << k; o[q++] = s[i++]; }
    k++;
  }
  free(head); free(prev); free(ml); free(mp); free(cost); return q;
}
