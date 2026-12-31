"""English staff roll: renders a scroll with the timing of STAFF.CPK, packs it as lossless two-colour Cinepak and rebuilds the Sega FILM file
with the original soundtrack.  credits.py -> work/build/STAFF.CPK  (+ work/ui/credits_scroll.png)"""
import json, os, struct
import numpy as np
from PIL import Image
import tr, vwf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(d):
    hl = struct.unpack(">I", d[4:8])[0]; n = struct.unpack(">I", d[0x3c:0x40])[0]
    return hl, [struct.unpack(">4I", d[0x40+16*i:0x50+16*i]) for i in range(n)]
def scroll():
    J = tr.load("credits"); y = 0; ops = []
    for r in J:
        if "head" in r:
            s = "-  " + r["head"] + "  -"; y += 10; ops.append(((320-vwf.width(s, "sub"))//2, y, s)); y += 24
        elif "center" in r: ops.append(((320-vwf.width(r["center"], "sub"))//2, y, r["center"])); y += 14
        elif "gap" in r: y += r["gap"]
        else:
            ops.append((40, y, r["role"]))
            for nm in r["names"]: ops.append((176, y, nm)); y += 14
            y += 8
    im = Image.new("RGB", (320, y + 14))
    for x, yy, s in ops:
        if x == 40 and vwf.width(s, "sub") > 130: raise ValueError("role too wide: " + s)
        vwf.draw(im, x, yy, vwf.clean(s), "sub", (255, 255, 255))
    return im
CB = b"".join(bytes(255 if p >> k & 1 else 0 for k in range(4)) + b"\0\0" for p in range(16))    # all 2x2 patterns: Y0-Y3, U, V
def frame(px, old):
    """224x320 bool array -> Cinepak frame (two strips); old = previous frame, or None for a key frame"""
    q = px[0::2, 0::2] | px[0::2, 1::2] << 1 | px[1::2, 0::2] << 2 | px[1::2, 1::2] << 3          # 2x2 pattern index, 112x160
    V = np.stack([q[0::2, 0::2], q[0::2, 1::2], q[1::2, 0::2], q[1::2, 1::2]], -1).astype("u1")   # 56x80x4
    flat = ((V == 0) | (V == 15)).all(-1); one = ((V == 15) * np.array([1, 2, 4, 8])).sum(-1)
    ch = None if old is None else (px != old).reshape(56, 4, 80, 4).any((1, 3)); body = b""
    for s in (0, 28):
        bits = []; words = []
        def flush():
            words.append(int("".join(map(str, bits)).ljust(32, "0"), 2).to_bytes(4, "big")); bits.clear()
        out = bytearray(); pend = bytearray()
        # the decoder reads a flag word when it runs out of bits, so data follows the word that describes it
        def emit(bb, dt):
            nonlocal pend
            for b in bb:
                if len(bits) == 32: flush(); out.extend(words.pop()); out.extend(pend); pend = bytearray()
                bits.append(b)
            pend += dt
        for y in range(s, s + 28):
            for x in range(80):
                v4 = not flat[y, x]; dt = V[y, x].tobytes() if v4 else bytes((int(one[y, x]),))
                if ch is None: emit((int(v4),), dt)
                elif not ch[y, x]: emit((0,), b"")
                else: emit((1, int(v4)), dt)
        if bits: flush(); out += words.pop() + pend
        out += bytes(-len(out) % 4)
        if ch is None: c = struct.pack(">HH", 0x2000, 4+len(CB)) + CB + struct.pack(">HH", 0x2200, 4+len(CB)) + CB + struct.pack(">HH", 0x3000, 4+len(out)) + out
        else: c = struct.pack(">HHHHHH", 0x2100, 4, 0x2300, 4, 0x3100, 4+len(out)) + out
        body += struct.pack(">6H", 0x1000 if ch is None else 0x1100, 12+len(c), 0, 0, 112, 320) + c
    n = 12 + len(body); pad = -n % 4
    return bytes((0 if ch is None else 1,)) + (n+pad-8).to_bytes(3, "big") + struct.pack(">HHH", 320, 224, 2) + b"\0\0" + body + bytes(pad)
def main():
    d = open(R + "/work/source/files/FILM/STAFF.CPK", "rb").read(); hl, E = load(d)
    V = [e for e in E if e[2] != 0xffffffff]; n = len(V); im = scroll(); im.save(R + "/work/ui/credits_scroll.png")
    a, b = 3*15, 132*15        # first line enters at 3 s; the last block is centred at 132 s and holds to the end
    stop = im.height - 14 - 105; spd = (stop + 224) / (b - a)
    A = np.asarray(im.convert("L")) > 127; A = np.pad(A, ((224, 224), (0, 0))).astype("u1"); old = None; fr = []
    for f in range(n):
        y = round(-224 + max(0, min(f, b) - a) * spd); px = A[y+224:y+448] if f < 146*15 else np.zeros((224, 320), "u1")
        key = f < 2 or f == n-1 or f % 150 == 0; fr.append((frame(px, None if key else old), key)); old = px
    out = bytearray(d[:hl]); body = bytearray(); vi = 0
    for i, (o, s, t, u) in enumerate(E):
        if t == 0xffffffff: x = d[hl+o:hl+o+s]
        else: x, key = fr[vi]; vi += 1; t = (t & 0x7fffffff) | (0 if key else 0x80000000)
        out[0x40+16*i:0x50+16*i] = struct.pack(">4I", len(body), len(x), t, u); body += x
    os.makedirs(R + "/work/build", exist_ok=True); open(R + "/work/build/STAFF.CPK", "wb").write(out + body)
    print("STAFF.CPK", len(d), "->", len(out)+len(body), "sectors", (len(d)+2047)//2048, "->", (len(out)+len(body)+2047)//2048, "scroll", im.size, "px/s %.1f" % (spd*15))
if __name__ == "__main__": main()
