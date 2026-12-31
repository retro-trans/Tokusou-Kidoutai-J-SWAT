"""Show every radio subtitle in a running mission and compare it with the simulator, pixel by pixel.
check_radio.py N [STATE] [--part I/K]   N = mission 1-3; STATE = emulator state inside that mission (default n_gN); I/K = every K-th clip only, so parts can run side by side
The mission keeps running, so the game can start a radio call of its own on top. That is seen in the state block (another record), counted, and the clip is shown again.
Queues the clip's text through the patch's own state block (no sound), so the drawing, paging, clearing and restoring code is the shipped one."""
import glob, json, shutil, struct, sys
import numpy as np
from PIL import Image
import build, engine, preview, tr, vwf
from emu import Emu, R
def main(m, st):
    bins = {k: build.rd("JSWAT0%d.BIN" % k) for k in (1, 2, 3)}; out, lab, _ = engine.mission(build.rd("2.BIN"), bins)
    V = {int(r["id"].split("/")[1]): r for r in tr.load("voice") if r["id"].startswith("IVENT%d/" % m) and r.get("cues")}
    tab = lab["tab%d" % m]-engine.FE; e = Emu(glob.glob(R + "/work/output/J-SWAT-EN-v" + open(R + "/tools/VERSION").read().strip() + "/*.cue")[0], st); f = R + "/work/emu/shots/radio%d.png" % m
    X0, Y0, X1, Y1 = engine.BX, engine.BY, engine.BX+engine.BW, engine.BY+engine.BH
    def grab(): e.shot(f); return np.asarray(Image.open(f).convert("L").crop((X0, Y0, X1, Y1))).astype(int)
    def want(p): return np.asarray(preview.sim("radio", [x for x in p[1:] if x]).convert("L").crop((X0, Y0, X1, Y1))) > 128
    def start(n):
        rec = engine.MI_X + struct.unpack(">H", out[tab+2*n:tab+2*n+2])[0]; e.poke(lab["state"], struct.pack(">II", rec, 0)); return struct.unpack(">H", out[rec-engine.FE:rec-engine.FE+2])[0]
    def own(rec): return struct.unpack(">II", e.mem(lab["state"], 8))[0] == rec
    def rec(n): return engine.MI_X + struct.unpack(">H", out[tab+2*n:tab+2*n+2])[0]
    def quiet():
        for i in range(120):
            if own(0): e.step(8); return
            e.step(10)
    def diff(g, p): return int(((g > 128) != want(p)).sum())
    i, k = map(int, sys.argv[sys.argv.index("--part")+1].split("/")) if "--part" in sys.argv else (0, 1)
    e.step(200); quiet(); base = grab(); bad = []; npage = nlong = cut = 0; f0 = f
    for n, r in sorted(V.items())[i::k]:
        P = engine.voice_pages(r); f = f0 + ".%d.png" % i
        for go in range(6):                                          # again when a call of the game cut in
            res = []; quiet(); dur = start(n); t = 0; ok = True
            for j, p in enumerate(P):
                mid = P[0][0]+6 if len(P) == 1 else (p[0] + (P[j+1][0] if j+1 < len(P) else dur))//2
                e.step(mid-t); t = mid; g = grab(); ok &= own(rec(n))
                if n == min(V) and j == 0: shutil.copy(f, R + "/work/ui/ingame/radio_%d.png" % (m-1)); json.dump([x for x in p[1:] if x], open(R + "/work/emu/shots/radio%d.json" % m, "w"))
                res.append(("page %d" % (j+1), diff(g, p)))
            if len(P) > 1 and ok:
                e.step(dur-t+8); g = grab(); ok &= own(0); res.append(("helmet not restored", int(np.abs(g-base).max()) if np.abs(g-base).max() > 12 else 0))
            if ok: break
            cut += 1
        else: res = [("never shown undisturbed", 1)]
        npage += len(P); nlong += len(P) > 1; bad += [(n, a, b) for a, b in res if b]
    print("mission %d: %d clips, %d pages compared, %d multi-page clips played to the end, %d shown again after a call of the game, wrong: %s" % (m, len(sorted(V)[i::k]), npage, nlong, cut, bad[:8] or "none")); e.quit(); return bool(bad)
if __name__ == "__main__": m = int(sys.argv[1]); sys.exit(main(m, sys.argv[2] if len(sys.argv) > 2 and sys.argv[2][0] != "-" else "n_g%d" % m))
