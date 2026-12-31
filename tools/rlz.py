"""RLZ archive: entries of [u32 comp_size, u32 raw_size, char name[12], LZSS data], back to back.
LZSS: 4 KiB ring (start 0xFEE, filled with 0), LSB-first flags, 1 = literal, refs = pos12|len4+3."""
import struct, sys, os
def unlz(b, size):
    out = bytearray(); ring = bytearray(4096); r = 0xFEE; i = 0; n = len(b)
    while len(out) < size and i < n:
        fl = b[i]; i += 1
        for k in range(8):
            if len(out) >= size or i >= n: break
            if fl >> k & 1:
                c = b[i]; i += 1; out.append(c); ring[r] = c; r = (r+1) & 4095
            else:
                if i+1 >= n: break
                p = b[i] | (b[i+1] & 0xF0) << 4; l = (b[i+1] & 15) + 3; i += 2
                for j in range(l):
                    c = ring[(p+j) & 4095]; out.append(c); ring[r] = c; r = (r+1) & 4095
    return bytes(out), i
def entries(d):
    o = 0
    while o + 20 <= len(d):
        c, s = struct.unpack(">II", d[o:o+8])
        if not s: break
        nm = d[o+8:o+20].split(b"\0")[0].decode("latin1")
        yield o, c, s, nm; o += 20 + c
def pack(b):
    """LZSS-pack bytes (C helper, else a greedy Python packer)."""
    import ctypes
    b = bytes(b); dll = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lzss.dll")
    if os.path.exists(dll):
        o = ctypes.create_string_buffer(len(b)*9//8 + 16)
        n = ctypes.CDLL(dll).pack(b, len(b), o); return o.raw[:n]
    out = bytearray(); i = 0; pos = {}
    while i < len(b):
        f = len(out); out.append(0)
        for k in range(8):
            if i >= len(b): break
            best = 0
            for j in reversed(pos.get(b[i:i+3], [])[-64:]):
                if i-j > 4095: break
                l = 3
                while l < 18 and i+l < len(b) and b[j+l] == b[i+l]: l += 1
                if l > best: best = l; bp = j
            n = best or 1
            if best: p = (0xFEE+bp) & 4095; out += bytes((p & 255, p >> 4 & 0xF0 | best-3))
            else: out[f] |= 1 << k; out.append(b[i])
            for j in range(i, i+n): pos.setdefault(b[j:j+3], []).append(j)
            i += n
    return bytes(out)
def rebuild(d, new):
    """Replace entries {name: bytes}; untouched entries keep their original packed bytes."""
    out = bytearray(); end = 0; left = dict(new)
    for o, c, s, nm in entries(d):
        body = d[o+20:o+20+c]; raw = left.pop(nm, None)
        if raw is not None and raw != unlz(body, s)[0]: body = pack(raw); s = len(raw)
        out += struct.pack(">II", len(body), s) + d[o+8:o+20] + body; end = o+20+c
    if left: raise KeyError(list(left))
    return bytes(out) + d[end:]
if __name__ == "__main__":
    for f in sys.argv[1:]:
        d = open(f, "rb").read(); print(f, len(d))
        od = os.path.splitext(f)[0] + "_rlz"; os.makedirs(od, exist_ok=True)
        for k, (o, c, s, nm) in enumerate(entries(d)):
            u, used = unlz(d[o+20:], s)
            print("  %2d %-12s @%06x comp %7d raw %7d used %d got %d  %r" % (k, nm, o, c, s, used, len(u), u[:16]))
            open(os.path.join(od, "%02d_%s" % (k, nm)), "wb").write(u)
