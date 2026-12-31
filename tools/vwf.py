"""Variable-width fonts for the patch. Converts the free fonts in tools/font to 1-bpp game glyphs (one u16 per row,
MSB = left) plus a width table, for characters 0x20-0x7E.
Everything is Fusion Pixel 12px proportional, always at its native size:
  sub  = 12 rows, baseline under row 9 (movie and radio subtitles, picture labels)
  talk = the same glyphs in the 16 rows of the game's briefing and evaluation text
vwf.py  -> work/ui/vwf_glyphs.png   (glyph sheet read back from the converted data)"""
import os, struct, functools
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = [chr(c) for c in range(0x20, 0x7F)]
FUSION = "fusion-pixel-12px-proportional-latin.otf"
SPEC = {"sub": (FUSION, 12, 12, 10), "talk": (FUSION, 12, 16, 13)}         # file, size, rows, baseline
MAP = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2014": "-", "\u2013": "-", "\u2026": "..."}
def clean(s):
    for a, b in MAP.items(): s = s.replace(a, b)
    bad = [c for c in s if c not in CH and c != "\n"]
    if bad: raise ValueError("no glyph for %r in %r" % (bad, s))
    return s
@functools.lru_cache(None)
def font(name):
    """-> (widths list, glyph rows [[u16]*h]) for 0x20-0x7E; widths include 1 px of spacing."""
    f, px, h, base = SPEC[name]; ft = ImageFont.truetype(R + "/tools/font/" + f, px)
    W = []; G = []
    for c in CH:
        im = Image.new("L", (32, h)); d = ImageDraw.Draw(im); d.fontmode = "1"
        d.text((2, base), c, font=ft, fill=255, anchor="ls")
        bb = im.getbbox()
        if not bb: W.append(3); G.append([0]*h); continue
        x0, x1 = bb[0], bb[2]; w = min(x1-x0, 15); rows = []
        for y in range(h): rows.append(sum(0x8000 >> x for x in range(w) if im.getpixel((x0+x, y))))
        W.append(w + 1); G.append(rows)
    return W, G
def width(s, name): W = font(name)[0]; return sum(W[ord(c)-32] for c in s)
def blob(name):
    W, G = font(name); b = bytes(W); b += bytes(-len(b) % 4); off = len(b)
    return b + b"".join(struct.pack(">H", v) for g in G for v in g), off
def wrap(s, name, limit):
    out = []; cur = ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if width(t, name) <= limit: cur = t
        else:
            if width(w, name) > limit: raise ValueError("word too wide: " + w)
            out.append(cur); cur = w
    if cur: out.append(cur)
    return out
def balance(s, name, limit, n=2):
    """Wrap to at most n lines of similar length."""
    L = wrap(s, name, limit)
    if len(L) < 2 or len(L) > n: return L
    k = limit
    while k > 20:
        k -= 4
        try: M = wrap(s, name, k)
        except ValueError: break
        if len(M) > len(L): break
        L = M
    return L
def paginate(s, name, limit, n=2):
    """Split into pages of at most n lines: fewest pages, breaking at sentence ends, then commas, with pages of similar length.
    In the briefing box ("talk") one more page is better than a break inside a phrase."""
    w = s.split(); N = len(w); best = {N: (0, 0, [])}
    for i in range(N-1, -1, -1):
        for j in range(i+1, N+1):
            t = " ".join(w[i:j]); L = wrap(t, name, limit)
            if len(L) > n: break
            if j not in best: continue
            c, k, P = best[j]; e = w[j-1][-1]; brk = 0 if j == N or e in ".!?" else 40 if e in ",;:" else 90
            v = (c + 1 + (brk == 90 and name == "talk"), k + brk + (max(0, limit - width(t, name))/limit*30)**2/30, [L] + P)
            if i not in best or v[:2] < best[i][:2]: best[i] = v
    return [balance(" ".join(q), name, limit, n) for q in best[0][2]]
def draw(im, x, y, s, name, col):
    W, G = font(name); px = im.load()
    for c in s:
        g = G[ord(c)-32]
        for j, r in enumerate(g):
            for i in range(16):
                if r & 0x8000 >> i and 0 <= x+i < im.width and 0 <= y+j < im.height: px[x+i, y+j] = col
        x += W[ord(c)-32]
    return x
if __name__ == "__main__":
    im = Image.new("RGB", (330, 150), (20, 20, 40)); y = 4
    for n in ("sub", "talk"):
        for s in ("ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789", "abcdefghijklmnopqrstuvwxyz .,!?:;'\"-()[]&%/", "J-SWAT has finally been ordered to deploy.", "The time limit is 15 minutes! Finish within 8."):
            draw(im, 4, y, s, n, (255, 255, 255)); y += SPEC[n][2] + 2
        y += 6
    os.makedirs(R + "/work/ui", exist_ok=True); im.resize((im.width*3, im.height*3), 0).save(R + "/work/ui/vwf_glyphs.png")
