"""Font check: looks for every expected text of the patch in the pictures filmed by font_tour.py, pixel by pixel.
font_check.py [SESSION...]
                       boxes: every briefing, evaluation and verdict page at the exact place where the simulator (preview.py) puts it
                       labels: every English picture label, as the Fusion Pixel mask images.py drew
A label counts as seen when all its ink pixels have one colour and the pixels around the strokes have another.  -> work/ui/font_check.json, work/ui/pairs"""
import collections, ctypes, glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import engine, images, preview, tr, vwf
R = engine.R; TOUR = R + "/work/emu/tour/"
def pages():
    out = {}
    for r in tr.load("script"):
        for i, p in enumerate(preview.pages(r)): out.setdefault(tuple(p), []).append("%s page %d" % (r["id"], i+1))
    vo = {r["id"]: r for r in tr.load("voice")}
    for k in ("BAD", "NORMAL", "GOOD"):
        for i, (_, a, b) in enumerate(engine.verdict_pages(vo["IROIRO/" + k])): out.setdefault(tuple(x for x in (a, b) if x), []).append("verdict %s page %d" % (k, i+1))
    return out
def labels():
    """every (text, scale, tracking, bold) that images.py and hud.py draw, recorded while they draw it"""
    import hud; seen = {}; o = images.mask
    def rec(s, z=1, track=1, bold=False): seen[(s, z, track, bold)] = 1; return o(s, z, track, bold)
    def fit(s, w, z=1, track=1, bold=False):
        for q in range(z, 0, -1):
            if o(s, q, track, bold).shape[1] <= w: return rec(s, q, track, bold)
        raise ValueError(s)
    keep = images.mask, images.fit, hud.mask, hud.fit; images.mask = rec; images.fit = fit; hud.mask = rec; hud.fit = fit
    try: images.files(); hud.build(open(R + "/work/source/files/IROIRO/GAME_rlz/03_PANEL10.2D", "rb").read())
    finally: images.mask, images.fit, hud.mask, hud.fit = keep
    return list(seen)
X0, Y0, X1, Y1 = 16, 172, 290, 208                    # the two text lines, without the screws of the frame and the page arrow
def box(P): return np.asarray(preview.sim("talk", list(P)).convert("L")).astype(int)[Y0:Y1, X0:X1] > 128
def tight(m): r = np.nonzero(m.any(1))[0]; c = np.nonzero(m.any(0))[0]; return m[r[0]:r[-1]+1, c[0]:c[-1]+1]
def init(PG, LB):
    global G_, L_, C_; G_ = PG; L_ = []; C_ = ctypes.CDLL(R + "/tools/findmask.dll"); rng = np.random.default_rng(1)
    for m in LB:
        y, x = np.nonzero(m); v, u = np.nonzero(~m); ink = (y*320+x).astype(np.int32); bg = (v*320+u).astype(np.int32); rng.shuffle(ink); rng.shuffle(bg); L_.append((m.shape, ink, bg))
def look(im, l, tol=14):
    (h, w), ink, bg = l; p = lambda v: v.ctypes.data_as(ctypes.c_void_p); return C_.find(p(im), 320, 224, w, h, p(ink), len(ink), p(bg), len(bg), tol, len(bg)*3//100)
def one(a):
    f, todo = a; im = np.ascontiguousarray(np.asarray(Image.open(f).convert("RGB"))); hits = []
    if im.shape != (224, 320, 3): return f, hits
    lit = im[Y0:Y1, X0:X1] @ np.array([.35, .4, .25]) > 140; sim = [(float((lit == m).mean()), float((lit & m).sum()/max(1, m.sum())), i) for i, m in enumerate(G_)]; s = max(sim)
    if s[1] > .9: hits.append(("page", s[2], s[0], int((lit != G_[s[2]]).sum()), 0))
    for i in todo:
        k = look(im, L_[i])
        if k >= 0: hits.append(("label", i, 1.0, k % 320, k//320))
    return f, hits
def main():
    P = pages(); K = list(P); PG = [box(p) for p in K]; L = []
    for s, z, t, b in labels():                      # moving lines are wider than the screen: look for pieces of up to 110 pixels
        q = [""]
        for w in s.split(" "):
            if images.mask(s, z, t, b).shape[1] > 288 and q[-1] and images.mask(q[-1] + " " + w, z, t, b).shape[1] > 110: q.append(w)
            else: q[-1] = (q[-1] + " " + w).strip()
        L += [(x, z, t, b) for x in q if len(x) > 1 and (x, z, t, b) not in L]; LB = [tight(images.mask(*l)) for l in L]
    fs = sorted(f for s in (sys.argv[1:] or ["*"]) for f in glob.glob(TOUR + s + "/[0-9]*.png")); best = {}
    order = sorted(range(len(fs)), key=lambda i: (i*7919) % 10007); todo = list(range(len(LB)))      # mixed order: most labels turn up early and are dropped
    with ProcessPoolExecutor(9, initializer=init, initargs=(PG, LB)) as ex:
        for k0 in range(0, len(fs), 60):
            for f, hits in ex.map(one, [(fs[i], todo) for i in order[k0:k0+60]], chunksize=2):
                for k, i, a, x, y in hits:
                    v = (a, -x) if k == "page" else (a, 0)
                    if (k, i) not in best or v > best[k, i][0]: best[k, i] = (v, f, x, y)
            todo = [i for i in todo if ("label", i) not in best]
    rep = dict(build=open(R + "/tools/VERSION").read().strip(), frames=len(fs), pages=[], labels=[])
    for i, p in enumerate(K):
        b = best.get(("page", i)); rep["pages"].append(dict(id=P[p], text=list(p), wrong_pixels=b and b[2], file=b and os.path.relpath(b[1], TOUR).replace("\\", "/")))
    for i, l in enumerate(L):
        b = best.get(("label", i)); rep["labels"].append(dict(text=l[0], scale=l[1], bold=l[3], x=b and b[2], y=b and b[3], file=b and os.path.relpath(b[1], TOUR).replace("\\", "/")))
    json.dump(rep, open(R + "/work/ui/font_check.json", "w", encoding="utf-8"), indent=1)
    pg = rep["pages"]; ok = [p for p in pg if p["wrong_pixels"] == 0]; print(len(fs), "pictures.  pages: %d of %d equal to the simulator in every pixel" % (len(ok), len(pg)))
    for p in pg:
        if p["wrong_pixels"] != 0: print("  ", "not seen" if p["file"] is None else "%d pixels differ in %s" % (p["wrong_pixels"], p["file"]), p["id"], p["text"])
    lb = rep["labels"]; print("labels: %d of %d found" % (sum(l["file"] is not None for l in lb), len(lb)))
    print("   not seen:", [l["text"] for l in lb if l["file"] is None])
if __name__ == "__main__": main()
