"""Play movies in the headless emulator and compare the subtitles on screen with movies.json.
check_movies.py [NAME...]   Reads the text area of a screenshot every half second; reports cue id seen against cue id due,
and compares the picture under each new cue with the same moment of the source movie (sync).
Each movie runs on a throw-away disc (work/build/test) whose directory entry for the new-game intro points at that movie; tracks
2-7 are hard links, so the real output is never touched."""
import glob, json, os, struct, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from emu import Emu, R
import vwf, engine, tr
EN = glob.glob(R + "/work/output/J-SWAT-EN-v" + open(R + "/tools/VERSION").read().strip() + "/*.cue")[0]
CUES = tr.load("movies"); STEP = 30
def render(c):
    im = Image.new("L", (320, 40)); L = engine.movie_lines(c)
    for i, l in enumerate(L): vwf.draw(im, (320-vwf.width(l, "sub"))//2, i*20, l, "sub", 255)
    a = np.asarray(im) > 0; return [r for r in (a[i*20:i*20+12] for i in range(len(L)))]
def seen(img, bank):
    a = np.asarray(img.convert("L")) > 200; lo = a[196:224]
    if not lo.any(): return None
    for cid, rows in bank.items():
        r = rows[0]; ok = any((lo[y:y+12] == r).mean() > .998 and r.sum() for y in range(0, 17))
        if ok and (len(rows) < 2 or any((lo[y:y+12] == rows[1]).mean() > .998 for y in range(8, 17))): return cid
    return "?"
def disc(name):
    if name == "JSWAT01": return EN
    import sector
    src = os.path.dirname(EN); d = R + "/work/build/test/" + name; os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + "/*"): os.remove(f)
    for f in os.listdir(src):
        if "(Track 01)" not in f: os.link(src + "/" + f, d + "/" + f)
        else: t1 = f
    b = bytearray(open(src + "/" + t1, "rb").read()); rec = lambda n: b.index(n.encode() + b".CPK;1") - 33
    p, q = rec("JSWAT01"), rec(name); b[p+2:p+18] = b[q+2:q+18]; k = p//2352*2352; x = bytearray(b[k:k+2352]); y = sector.seal(x); b[k:k+2352] = y if y is not None else x
    open(d + "/" + t1, "wb").write(b); return glob.glob(d + "/*.cue")[0]
def play(name):
    cues = CUES[name]; bank = {c["id"]: render(c) for c in cues}; e = Emu(disc(name)); d = R + "/work/emu/shots/movies/" + name; os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + "/*.png"): os.remove(f)
    e.step(1750); e.tap("Start", 120); e.tap("Start", 400); e.tap("Start", 520); e.tap("Start", 90)
    m = b"".join(e.mem(a, 4096) for a in range(0x06062000, 0x0607D000, 4096)); p = m.find(b"JSWAT01.CPK"); n = 0
    while p >= 0 and name != "JSWAT01": e.poke(0x06062000 + p, (name + ".CPK").encode()[:12] if len(name) == 7 else name.encode() + b".CPK"[:4]); n += 1; p = m.find(b"JSWAT01.CPK", p+1)
    e.step(5, "Start"); log = []; T = int((cues[-1]["end"] + 12)*60/STEP)
    for i in range(T):
        e.step(STEP); f = d + "/f.png"; e.shot(f); im = Image.open(f).convert("RGB"); s = seen(im, bank); log.append(s)
        if s and (s == "?" or s not in log[:-1]): im.save(d + "/%s_%04d.png" % (s.replace("?", "unknown"), i))
    e.quit(); return name, n, log
def sync(name, o):
    """Median difference (s) between the source-movie frame that matches each captured picture and the time it was captured"""
    out = []; pick = sorted(f for f in glob.glob(R + "/work/emu/shots/movies/" + name + "/JSWAT*.png")); pick = pick[::max(1, len(pick)//6)]
    for f in pick:
        t = int(f[-8:-4])*STEP/60 - o + STEP/60; a = np.asarray(Image.open(f).convert("L").crop((0, 26, 320, 198)).resize((80, 43)), float); t0 = max(0, t-2)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.2f" % t0, "-i", glob.glob(R + "/work/source/files/**/" + name + ".CPK", recursive=True)[0], "-t", "4", "-vf", "fps=15,scale=80:43,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        v = np.frombuffer(r, "u1").reshape(-1, 43, 80).astype(float)
        if a.std() < 6 or not len(v): continue
        e = np.abs(v - a).mean((1, 2)); out.append((round(t0 + e.argmin()/15 - t, 2), round(e.min(), 1)))
    return out
def judge(name, n, log):
    cues = CUES[name]; best = None                 # loading time before the first frame is unknown: find the offset that fits best
    due = lambda t: next((c["id"] for c in cues if c["start"] <= t < c["end"]), None)
    sc = [(sum(due(i*STEP/60 - o) == s for i, s in enumerate(log)), -o) for o in np.arange(0, 20, .1)]; k, o = max(sc); o = -o
    miss = [c["id"] for c in cues if c["id"] not in log]; bad = [(round(i*STEP/60 - o, 1), s, due(i*STEP/60 - o)) for i, s in enumerate(log) if s != due(i*STEP/60 - o)]
    far = [b for b in bad if not any(abs(b[0]-t) <= .6 for c in cues for t in (c["start"], c["end"]))]
    print("%s names %d samples %d match %d offset %.1fs cues seen %d/%d missing %s off-cue %s unknown %d" % (name, n, len(log), k, o, len(cues)-len(miss), len(cues), miss, [b for b in far if b[1] != "?"][:6], log.count("?")), "picture offsets (s, error):", sync(name, o))
if __name__ == "__main__":
    todo = sys.argv[1:] or list(CUES)
    with ThreadPoolExecutor(5) as t:
        for r in t.map(play, sorted(todo, key=lambda k: -CUES[k][-1]["end"])): judge(*r)
