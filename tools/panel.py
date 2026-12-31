"""Decode "SEGA SATURN SCR" cell screens (GAME.RLZ/PANEL10.2D). Header: section table {u32 off, u32 size} at 0x10, 0x20 ...
 0x20 = pattern names (0x10 header + planes of 64x64 2-word entries), 0x30 = 8x8 8bpp cells (0x10 header), 0x40 = palette, 0x50 = names/colour comments.
panel.py FILE OUT.png  draw every plane."""
import struct, sys
import numpy as np
from PIL import Image
from pix import pal, paint
def load(d):
    s = [struct.unpack(">II", d[0x10*i:0x10*i+8]) for i in range(1, 6)]
    return s
def planes(d):
    s = load(d); po, ps = s[1]; co, cs = s[2]; lo, ls = s[3]
    pn = np.frombuffer(d[po+16:po+ps], ">u2").reshape(-1, 64, 64, 2)
    cells = np.frombuffer(d[co+16:co+16+(cs-16)//64*64], "u1").reshape(-1, 8, 8)
    p = pal(d[lo+16:lo+16+512])
    return pn, cells, p
def render(pn, cells):
    out = np.zeros((512, 512), "u1")
    for y in range(64):
        for x in range(64):
            f, c = pn[y, x]; c = int(c & 0x7fff) >> 1
            if c < len(cells):
                g = cells[c]
                if f & 0x4000: g = g[:, ::-1]
                if f & 0x8000: g = g[::-1]
                out[y*8:y*8+8, x*8:x*8+8] = g
    return out
if __name__ == "__main__":
    d = open(sys.argv[1], "rb").read(); pn, cells, p = planes(d)
    print(load(d), pn.shape, cells.shape, sorted({int(v) for v in pn[..., 0].flat}))
    S = Image.new("RGB", (4*330, (len(pn)+3)//4*234), (60, 0, 60))
    for i in range(len(pn)):
        r = render(pn[i], cells); S.paste(paint(r[:224, :320], p), (i%4*330, i//4*234)); print(i, np.count_nonzero(r[224:]), np.count_nonzero(r[:, 320:]))
    S.save(sys.argv[2])
