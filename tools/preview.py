"""Rendering simulator for the patch fonts: reads the converted glyphs and width tables (vwf.font, the same data the build writes)
and draws them at the Saturn's 320x224 with the game's text boxes, wrap widths and line heights.
 preview.py            -> work/ui/preview/*.png  native-size boxes: longest and shortest lines, punctuation, every briefing page
 preview.py compare    -> finds the simulated lines in in-game screenshots (work/ui/ingame/*.png) pixel by pixel and saves pairs to work/ui/pairs
Boxes: briefing/evaluation text 272 wide, 2 lines per page, 20 px apart, font "talk"; movie subtitles 304 wide, 2 lines, 12 px apart,
font "sub"; the game draws the 288-pixel briefing sprite 289 pixels wide, so screen column 160 repeats column 159; radio box x80-235 y196-219, 150 wide, 2 lines, 12 px apart, font "sub"."""
import glob, json, os, sys
import numpy as np
from PIL import Image
import engine, tr, vwf
R = engine.R; J = lambda n: tr.load(n[:-5]); OUT = R + "/work/ui/"
def canvas(kind):
    im = Image.new("RGB", (320, 224), (0, 0, 0)); px = im.load()
    if kind == "talk":
        for y in range(172, 216):
            for x in range(8, 312): px[x, y] = (24, 24, 24)
    if kind == "radio":
        for y in range(224):
            for x in range(320): px[x, y] = (70, 80, 70)
        for y in range(engine.BY, engine.BY+engine.BH):
            for x in range(engine.BX, engine.BX+engine.BW): px[x, y] = (0, 0, 0)
    return im
def lines(kind, L):
    """[(text, x, y, font)] as the engine places them"""
    if kind == "talk": return [(l, 16, 172+20*i, "talk") for i, l in enumerate(L)]
    if kind == "movie": y = 199 if len(L) > 1 else 205; return [(l, (320-vwf.width(l, "sub"))//2, y+12*i, "sub") for i, l in enumerate(L)]
    y = engine.BY if len(L) > 1 else engine.BY+6; return [(l, engine.BX+(engine.BW-vwf.width(l, "sub"))//2, y+12*i, "sub") for i, l in enumerate(L)]
def sim(kind, L):
    im = canvas(kind)
    for l, x, y, f in lines(kind, L): vwf.draw(im, x, y, l, f, (255, 255, 255))
    if kind == "talk": a = np.asarray(im).copy(); a[172:216, 160:312] = a[172:216, 159:311].copy(); im = Image.fromarray(a)
    return im
def sheet(ims, out, cols=4):
    S = Image.new("RGB", (326*cols, 230*((len(ims)+cols-1)//cols)), (60, 0, 90))
    for i, m in enumerate(ims): S.paste(m, (i % cols*326, i//cols*230))
    S.save(out); print(out, len(ims))
def pages(r):
    out = []
    for p in r["en"]: out += vwf.paginate(vwf.clean(p), "talk", 272)
    return out
def compare():
    shots = json.load(open(OUT + "ingame/shots.json")); os.makedirs(OUT + "pairs", exist_ok=True); bad = 0
    for s in shots:
        a = Image.open(OUT + "ingame/" + s["file"]).convert("RGB"); g = np.asarray(a.convert("L")).astype(int); best = []
        for l, x, y, f in lines(s["kind"], s["lines"]):
            t = Image.new("L", (vwf.width(l, f)+2, vwf.SPEC[f][2])); vwf.draw(t, 0, 0, l, f, 255); m = np.asarray(t) > 0
            if s["kind"] == "talk" and m.shape[1] > 144: m = np.insert(m, 144, m[:, 143], 1)
            h, w = m.shape; c = []
            for dy in range(-10, 11):
                for dx in range(-8, 9):
                    z = g[max(0, y+dy):y+dy+h, x+dx:x+dx+w]
                    if z.shape != m.shape: continue
                    lit = z > (140 if s["kind"] == "talk" else 200); c.append((float((lit == m).mean()), dx, dy))
            best.append(max(c))
        ok = min(b[0] for b in best) >= .995; bad += not ok
        P = Image.new("RGB", (646, 224)); P.paste(sim(s["kind"], s["lines"]), (0, 0)); P.paste(a, (326, 0)); P.save(OUT + "pairs/" + s["file"])
        print("%-22s %s  glyph pixels equal %s  offset from simulator %s" % (s["file"], "PASS" if ok else "FAIL", ["%.4f" % b[0] for b in best], [b[1:] for b in best]))
    return bad
if __name__ == "__main__":
    if "compare" in sys.argv: sys.exit(compare() > 0)
    os.makedirs(OUT + "preview", exist_ok=True)
    s = {r["id"]: r for r in J("script.json")}; sheet([sim("talk", p) for i in ("B11", "B21", "B31") for p in pages(s[i])], OUT + "preview/briefing.png", 5)
    sheet([sim("talk", p) for i in "ABCDEFGHIJK" for p in pages(s[i])], OUT + "preview/evaluation.png", 5)
    m = [c for k in J("movies.json").values() for c in k]; w = sorted(m, key=lambda c: max(vwf.width(l, "sub") for l in engine.movie_lines(c)))
    sheet([sim("movie", engine.movie_lines(c)) for c in w[-10:] + w[:4] + [c for c in m if "[" in c["en"]][:4]], OUT + "preview/movies.png", 5)
    v = [(p[1:], r["id"]) for r in J("voice.json") if r.get("cues") and r["id"].startswith("IVENT") for p in engine.voice_pages(r)]
    u = sorted({tuple(x for x in p if x) for p, _ in v}, key=lambda p: max(vwf.width(l, "sub") for l in p)); sheet([sim("radio", list(p)) for p in u[-14:] + u[:4]], OUT + "preview/radio.png", 5)
