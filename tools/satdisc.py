"""Read the J-SWAT disc (split-track BIN/CUE): ISO9660 listing and file reads across both data tracks."""
import struct, sys, glob, os, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "Tokuso Kidoutai J-SWAT (Japan) (Track %02d).bin")
SEC = 2352

class Disc:
    """LBA 0 = first sector of track 1; each track's file includes its pregap, as in the CUE."""
    def __init__(self, base=BASE):
        self.tracks = []; lba = 0
        for n in range(1, 13):
            p = base % n; cnt = os.path.getsize(p) // SEC
            self.tracks.append((lba, cnt, p)); lba += cnt
        self.f = {}
    def raw(self, lba):
        for i, (s, c, p) in enumerate(self.tracks):
            if s <= lba < s + c:
                f = self.f.setdefault(i, open(p, "rb")); f.seek((lba - s) * SEC); return f.read(SEC)
        raise ValueError(lba)
    def data(self, lba):
        r = self.raw(lba)
        if r[15] == 1: return r[16:16+2048]
        if r[18] & 0x20: return r[24:24+2324]   # form 2
        return r[24:24+2048]
    def dir(self, lba, size, path=""):
        d = b"".join(self.data(lba+i)[:2048] for i in range((size+2047)//2048)); out = []; o = 0
        while o < len(d):
            n = d[o]
            if n == 0: o = (o // 2048 + 1) * 2048; continue
            e = d[o:o+n]; l = struct.unpack(">I", e[6:10])[0]; s = struct.unpack(">I", e[14:18])[0]
            fl = e[25]; nl = e[32]; nm = e[33:33+nl]
            xa = e[33+nl+(1-nl%2):]
            if nm not in (b"\0", b"\1"):
                name = path + nm.decode("latin1").split(";")[0]
                out.append((name, l, s, fl, xa.hex()))
                if fl & 2: out += self.dir(l, s, name + "/")
            o += n
        return out
    def files(self):
        pvd = self.data(16); r = pvd[156:190]
        return self.dir(struct.unpack(">I", r[6:10])[0], struct.unpack(">I", r[14:18])[0])

if __name__ == "__main__":
    d = Disc()
    for t in d.tracks: print(t[0], t[1], os.path.basename(t[2]))
    print(d.data(0)[:256])
    for f in d.files(): print("%-30s lba %6d size %9d flags %02x %s" % f)
