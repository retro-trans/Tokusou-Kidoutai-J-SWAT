"""Decode J-SWAT pictures to PNG, and re-encode them in place.
Sheets: char magic[16] ("PIX ONLY" / "PIX&PALET"); 16-byte records [u16 mode, u16 junk, u16 w, u16 h, u32 off, u32 size]
until an 'ffff' record. mode: 0x00 = 4bpp, 0x20 = 8bpp, 0x28 = RGB555 (or 32-bit when the space allows). In PIX&PALET sheets `off` points at the palette
(16 or 256 colours) that precedes the pixels; in PIX ONLY sheets it points at the pixels and the palette lives elsewhere.
Pictures: "DC" u16 w u16 h, RGB555 pixels; "PP" u16 w u16 h, 256-colour palette, 8bpp pixels."""
import struct, sys, os
import numpy as np
from PIL import Image
def rgb(v): return ((v&31)*255//31, (v>>5&31)*255//31, (v>>10&31)*255//31)
def pal(b): return [rgb(v) for v in struct.unpack(">%dH" % (len(b)//2), b)]
def records(d):
    o = 16; out = []
    while o + 16 <= len(d):
        m, x, w, h, off, sz = struct.unpack(">HHHHII", d[o:o+16])
        if m == 0xffff: break
        out.append((m, w, h, off)); o += 16
    return out
def grey(n): return [(i*255//(n-1),)*3 for i in range(n)]
def direct(b, w, h):
    v = np.frombuffer(b, ">u2").reshape(h, w).astype(int)
    return Image.fromarray(np.stack([((v>>s)&31)*255//31 for s in (0,5,10)], -1).astype("u1"), "RGB")
def true32(b, w, h): return Image.fromarray(np.frombuffer(b, "u1").reshape(h, w, 4)[..., [3, 2, 1]].copy(), "RGB")
def idx(b, w, h, bpp):
    a = np.frombuffer(b, "u1")
    if bpp == 4: a = np.stack([a>>4, a&15], -1).reshape(-1)
    return a.reshape(h, w)
def paint(a, p):
    p = (p + [(255,0,255)]*256)[:256]
    im = Image.fromarray(a.astype("u1"), "P"); im.putpalette(sum(map(list, p), [])); return im.convert("RGB")
def decode(d, r, extpal=None):
    """-> (image, index array or None, palette or None)"""
    m, w, h, off = r
    if m == 0x28:
        nx = min([q[3] for q in records(d) if q[3] > off] + [len(d)])
        if nx - off >= w*h*4: return true32(d[off:off+w*h*4], w, h), None, None      # 0x80 B G R, only the still title picture
        return direct(d[off:off+w*h*2], w, h), None, None
    bpp = 4 if m < 0x18 else 8; n = 1 << bpp
    if d[:9] == b"PIX&PALET": p = pal(d[off:off+2*n]); off += 2*n
    else: p = extpal or grey(n)
    a = idx(d[off:off+w*h*bpp//8], w, h, bpp)
    return paint(a, p), a, p
def pictures(d, extpal=None):
    if d[:3] == b"PIX":
        for k, r in enumerate(records(d)):
            try: yield "%03d_%02x_%dx%d" % (k, r[0], r[1], r[2]), decode(d, r, extpal)[0]
            except ValueError as e: print("  bad", k, r, e)
    elif d[:2] == b"DC":
        w, h = struct.unpack(">HH", d[2:6]); yield "%dx%d" % (w, h), direct(d[6:6+w*h*2], w, h)
    elif d[:2] == b"PP":
        w, h = struct.unpack(">HH", d[2:6]); yield "%dx%d" % (w, h), paint(idx(d[518:518+w*h], w, h, 8), pal(d[6:518]))
if __name__ == "__main__":
    out = sys.argv[1]
    for f in sys.argv[2:]:
        d = open(f, "rb").read()
        b = f.replace("\\", "/").split("files/")[-1].replace("/", "_"); n = 0
        for nm, im in pictures(d):
            os.makedirs(out, exist_ok=True); im.save(os.path.join(out, b + "__" + nm + ".png")); n += 1
        if n: print(b, n)
