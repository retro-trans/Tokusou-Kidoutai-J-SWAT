"""Build the English disc.  build.py [--check]   (version in tools/VERSION)
  source discs  : untouched BIN/CUE in the project root
  output        : work/output/J-SWAT-EN-vX/ (tracks 01, 02 rebuilt; audio tracks hard-linked or copied) + CUE
  --check       : only assemble all replacement files and report sizes
A no-change run (--null) must reproduce the original tracks byte for byte."""
import glob, hashlib, json, os, shutil, struct, sys, time
import engine, tr, vwf, rlz
from satdisc import Disc, SEC
from sector import seal
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = R + "/work/source/files/"
VER = open(R + "/tools/VERSION").read().strip()
TALK_W = 272
rd = lambda n: open(F + n, "rb").read()
def talk(r):
    """Paragraphs -> message bytes; every paragraph starts on a new two-line page."""
    out = []
    for p in r["en"]:
        for q in vwf.paginate(vwf.clean(p), "talk", TALK_W): out += q + [""]*(2-len(q))
    while out[-1] == "": out.pop()
    return "\n".join(out).encode("ascii")
def tables(new):
    J = {r["file"]: r for r in tr.load("script")}
    from extract_text import tables as T, message
    done = {}
    for a, k, nm, t in T():
        r = J.pop(nm); m = message(t)
        if hashlib.sha1(m).hexdigest()[:12] != r["sha"]: raise ValueError("source changed: " + nm)
        b = talk(r); t = bytearray(t); t[0x8000:0x8000+len(m)+3] = bytes(len(m)+3)
        t[0x8000:0x8000+len(b)+3] = b"\0" + b + b"\1\1"; done.setdefault(a, {})[nm] = bytes(t)
    if J: raise KeyError(list(J))
    for a, e in done.items(): new.setdefault(a, {}).update(e)
def replacements():
    out = {}; arc = {}
    out["1.BIN"], _ = engine.front(rd("1.BIN"))
    bins = {m: rd("JSWAT0%d.BIN" % m) for m in (1, 2, 3)}
    out["2.BIN"], lab, _ = engine.mission(rd("2.BIN"), bins)
    for m in bins: out["JSWAT0%d.BIN" % m] = engine.stage(m, bins[m], lab)
    out["0.BIN"] = engine.main_bin(rd("0.BIN"), lab)
    tables(arc)
    if os.path.exists(R + "/tools/images.py"):
        import images
        images.apply(arc, out)
    for a, e in arc.items(): out["IROIRO/" + a] = rlz.rebuild(rd("IROIRO/" + a), e)
    for n in ("STAFF.CPK", "JSTITLE.CPK"):       # made by credits.py and title.py
        s = R + "/work/build/" + n
        if not os.path.exists(s): raise FileNotFoundError(n + ": run credits.py and title.py first")
        out["FILM/" + n] = open(s, "rb").read()
    return out
class Image:
    """Writable copy of the two data tracks"""
    def __init__(self, src, outdir):
        self.d = Disc(); self.w = {}; self.o = outdir; self.src = src
    def write(self, lba, data, last=None):
        """Replace the 2048 user bytes of a sector; keep its header, sub-header (or set the end-of-file bits)"""
        r = bytearray(self.w.get(lba) or self.d.raw(lba)); o = 16 if r[15] == 1 else 24
        if r[15] == 2 and last is not None: r[16:24] = (b"\0\0\x88\0" if last else b"\0\0\x08\0") * 2
        r[o:o+2048] = data.ljust(2048, b"\0"); self.w[lba] = seal(r)
    def user(self, lba):
        r = self.w.get(lba) or self.d.raw(lba); o = 16 if r[15] == 1 else 24; return r[o:o+2048]
    def file(self, lba, data, same=False):
        n = (len(data)+2047)//2048
        for i in range(n): self.write(lba+i, data[2048*i:2048*i+2048], i == n-1 if lba >= 316 and not same else None)
def record_positions(d):
    """name -> (sector, offset in sector) of each directory record"""
    pvd = d.data(16); root = pvd[156:190]; out = {}
    def walk(lba, size, path):
        for s in range((size+2047)//2048):
            b = d.data(lba+s); o = 0
            while o < 2048 and b[o]:
                e = b[o:o+b[o]]; nm = e[33:33+e[32]]
                if nm not in (b"\0", b"\1"):
                    n = path + nm.decode("latin1").split(";")[0]; out[n] = (lba+s, o)
                    if e[25] & 2: walk(struct.unpack(">I", e[6:10])[0], struct.unpack(">I", e[14:18])[0], n + "/")
                o += b[o]
    walk(struct.unpack(">I", root[6:10])[0], struct.unpack(">I", root[14:18])[0], ""); return out
def patch(img, out):
    d = img.d; files = {f[0]: f for f in d.files()}; pos = record_positions(d); log = []
    staff = files["FILM/STAFF.CPK"]; end = staff[1] + (staff[2]+2047)//2048
    free = staff[1] + (len(out.get("FILM/STAFF.CPK", bytes(staff[2])))+2047)//2048
    lbas = sorted(f[1] for f in files.values()) + [end]
    for n, b in sorted(out.items(), key=lambda x: x[0] != "FILM/STAFF.CPK"):
        _, lba, size, fl, xa = files[n]; need = (len(b)+2047)//2048; room = min(l for l in lbas if l > lba) - lba
        if lba < 316: room = 224 - lba + 60          # track 1: free zero sectors follow 0.BIN
        new = lba
        if need > room:
            new = free; free += need
            if free > end: raise ValueError("disc tail full")
        img.file(new, b, new == lba and need == (size+2047)//2048)     # same extent: sub-headers stay as they are
        if new != lba or len(b) != size:
            s, o = pos[n]; u = bytearray(img.user(s))
            struct.pack_into("<I", u, o+2, new); struct.pack_into(">I", u, o+6, new)
            struct.pack_into("<I", u, o+10, len(b)); struct.pack_into(">I", u, o+14, len(b)); img.write(s, bytes(u))
        log.append((n, lba, size, new, len(b)))
    if "FILM/STAFF.CPK" in out:
        for l in range(free, end): img.write(l, b"", False)     # blank what is left of the old staff roll
    return log
def main():
    t0 = time.time(); null = "--null" in sys.argv; out = {} if null else replacements()
    if null:
        d = Disc(); out = {n: rd(n) for n in ("0.BIN", "1.BIN", "2.BIN", "IROIRO/BRIF.RLZ", "FILM/STAFF.CPK")}
    for n, b in sorted(out.items()): print("  %-24s %8d -> %8d" % (n, len(rd(n)), len(b)))
    if "--check" in sys.argv: return
    od = R + "/work/output/J-SWAT-EN-v%s" % VER; os.makedirs(od, exist_ok=True)
    img = Image(None, od); log = patch(img, out)
    if null:
        bad = [l for l, r in img.w.items() if r != img.d.raw(l)]; print("null rebuild: %d sectors rewritten, %d differ" % (len(img.w), len(bad)), bad[:5]); return
    cue = open(glob.glob(R + "/Tokuso*.cue")[0]).read(); base = "J-SWAT (English v%s) (Track %%02d).bin" % VER
    for i, (s, c, p) in enumerate(img.d.tracks):
        q = od + "/" + base % (i+1); cue = cue.replace(os.path.basename(p), base % (i+1))
        if os.path.exists(q): os.remove(q)
        if i > 1:
            try: os.link(p, q)
            except OSError: shutil.copyfile(p, q)
            continue
        shutil.copyfile(p, q)
        with open(q, "r+b") as f:
            for l in sorted(img.w):
                if s <= l < s + c: f.seek((l-s)*SEC); f.write(img.w[l])
    open(od + "/J-SWAT (English v%s).cue" % VER, "w").write(cue)
    json.dump([dict(file=n, old_lba=a, old_size=b, lba=c, size=e) for n, a, b, c, e in log], open(R + "/work/build/layout.json", "w"), indent=1)
    print("built", od, "%d sectors changed, %.0f s" % (len(img.w), time.time()-t0))
if __name__ == "__main__": main()
