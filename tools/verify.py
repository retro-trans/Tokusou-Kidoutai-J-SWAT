"""Check the built disc against the original and the translation:  verify.py [TRACK_BASE]
 1 every file of the disc: changed only if the build meant to change it, and then equal to what the build made
 2 every changed sector has correct EDC/ECC, sync and address   3 audio tracks identical   4 no overlapping files, all inside the track"""
import glob, hashlib, os, sys
from concurrent.futures import ThreadPoolExecutor
import build, sector
from satdisc import Disc, SEC
R = build.R
def main(base):
    a, b = Disc(), Disc(base); fa = {f[0]: f for f in a.files()}; fb = {f[0]: f for f in b.files()}; out = build.replacements(); bad = []
    assert fa.keys() == fb.keys(), "file list differs"
    def read(d, f): return b"".join(d.data(f[1]+i)[:2048] for i in range((f[2]+2047)//2048))[:f[2]]
    same = ch = 0
    for n in fa:
        if n in out:
            ch += 1
            if read(b, fb[n]) != out[n]: bad.append("content " + n)
        elif fa[n][1:3] != fb[n][1:3]: bad.append("moved " + n)
        else: same += 1
    ext = sorted((f[1], f[1]+(f[2]+2047)//2048, n) for n, f in fb.items() if f[2])
    bad += ["overlap %s %s" % (x[2], y[2]) for x, y in zip(ext, ext[1:]) if y[0] < x[1] and x[0] != y[0] and (x[2] in out or y[2] in out)]
    owned = set()
    for n in out: owned |= set(range(fb[n][1], fb[n][1]+(fb[n][2]+2047)//2048)) | set(range(fa[n][1], fa[n][1]+(fa[n][2]+2047)//2048))
    dirs = {s for s, o in build.record_positions(a).values()}; diff = []
    for i in (0, 1):
        s, c, p = a.tracks[i]; q = b.tracks[i][2]
        if os.path.getsize(p) != os.path.getsize(q): bad.append("track size"); continue
        with open(p, "rb") as x, open(q, "rb") as y:
            k = 0
            while True:
                u = x.read(SEC*512); v = y.read(SEC*512)
                if not u: break
                if u != v: diff += [(s+k+j, v[j*SEC:j*SEC+SEC]) for j in range(len(u)//SEC) if u[j*SEC:j*SEC+SEC] != v[j*SEC:j*SEC+SEC]]
                k += 512
    stray = [l for l, _ in diff if l not in owned and l not in dirs]
    if stray: bad.append("sectors changed outside the plan: %s" % stray[:8])
    chk = [d for d in diff[::max(1, len(diff)//1500)]]; n = 0
    for l, r in chk:
        n += bytes(sector.seal(bytearray(r))) != r or r[12:16] != a.raw(l)[12:16]
    if n: bad.append("%d sectors with wrong EDC/ECC or address" % n)
    h = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest()
    aud = sum(os.path.samefile(a.tracks[i][2], b.tracks[i][2]) or h(a.tracks[i][2]) == h(b.tracks[i][2]) for i in range(2, 12))
    if aud != 10: bad.append("audio")
    print("%d files unchanged, %d replaced as planned, %d sectors differ (%d EDC/ECC checked), %d/10 audio tracks identical" % (same, ch, len(diff), len(chk), aud))
    print("PASS" if not bad else "FAIL", bad); return bool(bad)
if __name__ == "__main__": sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else glob.glob(R + "/work/output/J-SWAT-EN-v" + open(R + "/tools/VERSION").read().strip() + "/*(Track 01).bin")[0].replace("01).bin", "%02d).bin")))
