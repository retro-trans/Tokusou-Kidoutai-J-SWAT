"""Sega FILM (.CPK) container: header, sample table. film.py FILE... prints a summary."""
import struct, sys
def parse(d):
    assert d[:4] == b"FILM"; hl = struct.unpack(">I", d[4:8])[0]
    fc, h, w, bpp, ch, bits, unk, rate = d[24:28], *struct.unpack(">II", d[28:36]), d[36], d[37], d[38], d[39], struct.unpack(">H", d[40:42])[0]
    s = 16 + struct.unpack(">I", d[20:24])[0]; assert d[s:s+4] == b"STAB"
    base, n = struct.unpack(">II", d[s+8:s+16]); sm = []
    for i in range(n):
        o, z, a, b = struct.unpack(">IIII", d[s+16+16*i:s+32+16*i]); sm.append((hl+o, z, a, b))
    return dict(hdr=hl, fourcc=fc, w=w, h=h, ch=ch, bits=bits, rate=rate, base=base, samples=sm)
def video(p):
    "[(pts_ticks, dur_ticks, key, offset, size)]"
    return [(a & 0x7fffffff, b, not a >> 31, o, z) for o, z, a, b in p["samples"] if a != 0xffffffff]
if __name__ == "__main__":
    for f in sys.argv[1:]:
        p = parse(open(f, "rb").read()); v = video(p)
        print(f.split("/")[-1], p["fourcc"], "%dx%d" % (p["w"], p["h"]), "ch%d %dbit %dHz" % (p["ch"], p["bits"], p["rate"]), "base", p["base"],
              "samples", len(p["samples"]), "video", len(v), "keys", sum(x[2] for x in v), "end %.2fs" % ((v[-1][0]+v[-1][1])/p["base"]), "dur", sorted({x[1] for x in v})[:5])
