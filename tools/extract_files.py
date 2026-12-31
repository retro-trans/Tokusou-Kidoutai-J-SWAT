"""Extract every disc file to work/source/files. XA-interleaved files are read by following the
file-number subheader. Also unpacks the IROIRO/*.RLZ archives next to them.   extract_files.py"""
import glob, os, sys
import rlz
from satdisc import Disc, ROOT
OUT = os.path.join(ROOT, "work", "source", "files")
def read(d, lba, size, fl_xa=""):
    xa = bytes.fromhex(fl_xa) if fl_xa else b""
    attr = int.from_bytes(xa[4:6], "big") if len(xa) >= 14 else 0
    fno = xa[8] if len(xa) >= 14 else 0
    if attr & 0x2000 and fno:           # interleaved: collect only sectors of this file number
        out = b""; i = lba; n = 0
        while n < size:
            r = d.raw(i); i += 1
            if r[15] == 2 and r[16] == fno:
                form2 = r[18] & 0x20; out += r[24:24+(2324 if form2 else 2048)]; n += 2048
                if r[18] & 0x80: break
        return out
    return b"".join(d.data(lba+i) for i in range((size+2047)//2048))[:size]
if __name__ == "__main__":
    d = Disc(); odd = set()
    for n, l, s, f, xa in d.files():
        if f & 2: continue
        r = d.raw(l); a = xa[8:12] if len(xa) >= 28 else ""
        key = (a, r[15], r[16:20].hex() if r[15] == 2 else "")
        if key not in odd: odd.add(key); print(n, key, xa)
        p = os.path.join(OUT, n); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(read(d, l, s, xa))
    for f in glob.glob(os.path.join(OUT, "IROIRO", "*.RLZ")):
        b = open(f, "rb").read(); od = f[:-4] + "_rlz"; os.makedirs(od, exist_ok=True)
        for k, (o, c, s, nm) in enumerate(rlz.entries(b)): open(os.path.join(od, "%02d_%s" % (k, nm)), "wb").write(rlz.unlz(b[o+20:], s)[0])
