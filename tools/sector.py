"""CD sector EDC/ECC for Mode 1 and Mode 2 form 1 (raw 2352-byte sectors).  sector.py = self-test on the original disc."""
import struct
EDC = []
for i in range(256):
    e = i
    for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC.append(e)
F = [0]*256; B = [0]*256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0); F[i] = j & 255; B[i ^ (j & 255)] = i
def edc(b):
    e = 0
    for c in b: e = (e >> 8) ^ EDC[(e ^ c) & 255]
    return struct.pack("<I", e)
def ecc(s, major, minor, mm, mi):
    n = major*minor; o = bytearray(major*2)
    for M in range(major):
        i = (M >> 1)*mm + (M & 1); a = b = 0
        for _ in range(minor):
            t = s[i]; i += mi
            if i >= n: i -= n
            a ^= t; b ^= t; a = F[a]
        a = B[F[a] ^ b]; o[M] = a; o[M+major] = a ^ b
    return o
def seal(sec):
    """Recompute EDC/ECC of a raw data sector in place."""
    s = bytearray(sec)
    if s[15] == 1:
        s[2064:2068] = edc(s[:2064]); s[2068:2076] = bytes(8); hdr = None
    elif s[15] == 2 and not s[18] & 0x20:
        s[2072:2076] = edc(s[16:2072]); hdr = bytes(s[12:16]); s[12:16] = bytes(4)
    else: raise ValueError("not a mode 1 / form 1 sector")
    s[2076:2248] = ecc(s[12:2076], 86, 24, 2, 86); s[2248:2352] = ecc(s[12:2248], 52, 43, 86, 88)
    if hdr: s[12:16] = hdr
    return bytes(s)
if __name__ == "__main__":
    from satdisc import Disc
    d = Disc(); bad = 0
    L = [0, 16, 39, 100, 223, 616, 669, 670, 696, 700, 895, 21853, 100000, 167121, 173204]
    for l in L:
        r = d.raw(l)
        if r[15] == 2 and r[18] & 0x20: print(l, "form 2"); continue
        ok = seal(r) == r; bad += not ok; print(l, r[15], r[16:20].hex(), ok)
    print("bad", bad)
