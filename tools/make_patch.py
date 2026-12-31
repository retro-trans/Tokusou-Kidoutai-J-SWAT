"""make_patch.py -> work/output/J-SWAT-EN-vX-patch/ : one xdelta per changed track + CUE; then applies them to the original tracks and compares.
Needs xdelta3 (set XDELTA3 or have it on the PATH)."""
import glob, hashlib, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from build import R, VER
from satdisc import Disc
X = os.environ.get("XDELTA3") or shutil.which("xdelta3") or sys.exit("xdelta3 not found: set XDELTA3")
KNOWN = ("894e75217efee64184af6a027699640867839e88", "418302cb2f0fa9681487b2481a87e3e533e1be2c")
def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        while b := f.read(1 << 24): h.update(b)
    return h.hexdigest()
def one(i):
    src = Disc().tracks[i][2]; new = R + "/work/output/J-SWAT-EN-v%s/J-SWAT (English v%s) (Track %02d).bin" % (VER, VER, i+1)
    out = O + "/J-SWAT English v%s (Track %02d).xdelta" % (VER, i+1); chk = R + "/work/build/patched%d.bin" % i
    if sha(src) != KNOWN[i]: raise SystemExit("source track %d is not the known one" % (i+1))
    subprocess.run([X, "-f", "-9", "-S", "djw", "-B", "268435456", "-A", "-e", "-s", src, new, out], check=True)
    subprocess.run([X, "-f", "-d", "-B", "268435456", "-s", src, out, chk], check=True); a, b = sha(new), sha(chk); os.remove(chk)
    return i+1, os.path.getsize(out), a, a == b
if __name__ == "__main__":
    O = R + "/work/output/J-SWAT-EN-v%s-patch" % VER; os.makedirs(O, exist_ok=True); bad = 0
    with ThreadPoolExecutor(2) as t:
        for n, s, h, ok in t.map(one, (0, 1)): print("track %02d patch %d bytes, result sha1 %s, clean apply %s" % (n, s, h, "PASS" if ok else "FAIL")); bad += not ok
    sys.exit(bad > 0)
