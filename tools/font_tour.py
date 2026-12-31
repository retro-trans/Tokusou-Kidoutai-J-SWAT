"""Films every text screen of the current build (tools/VERSION) from cold boots, for the font check (font_check.py).
font_tour.py [SESSION...]  -> work/emu/tour/<session>/NNN.png, one picture per change on screen
Sessions: boot, options, movsel (unlocked in RAM), auto auto2 auto3 (briefing, equipment, tactics), briefSTAGE_TRIES (other target times), gear and tactics (by hand), evSTAGE_SCORE, rankSCORE and advice1-2 (stage,
end of mission, score and advice poked), save, music, guns (X in mission 1), heavy (too much weight), sv1 sv3 sv6 sv8 sv12 (save-check state poked), m1 m2 m3 (states n_gN in the mission, for check_radio.py). Everything else is played with the pad."""
import glob, os, struct, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import font_check, images
from emu import Emu, R
def tight(m): r = np.nonzero(m.any(1))[0]; c = np.nonzero(m.any(0))[0]; return m[r[0]:r[-1]+1, c[0]:c[-1]+1]
VER = open(R + "/tools/VERSION").read().strip(); CUE = glob.glob(R + "/work/output/J-SWAT-EN-v%s/*.cue" % VER)[0]; OUT = R + "/work/emu/tour/"
SIG = {n: open(R + "/work/source/files/%d.BIN" % n, "rb").read(64) for n in (1, 2)}
class T(Emu):
    def __init__(s, name):
        s.dir = OUT + name; os.makedirs(s.dir, exist_ok=True); s.k = 0; s.last = None; s.lab = {}
        for f in glob.glob(s.dir + "/*.png"): os.remove(f)
        super().__init__(CUE)
    def film(s, n, every=30, *b):
        """n frames, a picture every `every` frames when something changed"""
        for i in range(0, n, every):
            s.step(every, *b); f = s.shot(s.dir + "/%03d.png" % s.k); a = np.asarray(Image.open(f).convert("RGB")).astype(int)
            if s.last is not None and a.shape == s.last.shape and (np.abs(a-s.last).max(-1) > 24).sum() < 12: os.remove(f)
            else: s.last = a; s.k += 1
    def sees(s, *T):
        """is one of these labels on screen now, in any colour?"""
        f = s.shot(s.dir + "/now.png"); im = np.ascontiguousarray(np.asarray(Image.open(f).convert("RGB"))); os.remove(f)
        if im.shape != (224, 320, 3): return False
        for t in T:
            if t not in s.lab: font_check.init([], [tight(images.mask(t))]); s.lab[t] = font_check.L_[0]
            if font_check.look(im, s.lab[t]) >= 0: return True
        return False
    def hit(s, b, n=60, every=30): s.step(5, b); s.film(n, every)
    def title(s, film=False):
        s.step(1750); s.tap("Start", 120); s.tap("Start", 400); s.tap("Start", 520); s.tap("Start", 90)
    def on(s, k): return s.mem(0x06062000, 64) == SIG[k]
    def game(s, m=1, tries=0):
        s.title(); s.tap("Start", 400)
        if m > 1: s.poke(0x0602C0EC, bytes([m]))
        if tries: s.poke(0x0602C15A, struct.pack(">H", tries))          # picks the target time: 0-2, 3-4, 5
        s.tap("Start", 500)
    def mission(s, m):
        s.game(m); n = 0
        for i in range(90):
            s.tap("Start" if i % 2 else "C", 60)
            if s.on(2) and s.mem(0x0602A5DD, 1) == b"\3": n += 1
            if n > 2: break
        s.step(60); p = s.mem(0x0602C9C0, 2); s.step(12, "Left"); s.step(6)
        if s.mem(0x0602C9C0, 2) == p: s.tap("Start", 40)
def boot(e): e.film(5200, 40)
def options(e):
    e.title(); e.film(30); e.hit("Down"); e.hit("C", 420); e.hit("C", 240)
    for i in range(6): e.hit("Down", 45, 15)
    e.hit("C", 90, 6); e.hit("Down", 60, 4); e.hit("C", 90, 6); e.hit("Start", 240); e.hit("B", 120)
    e.hit("Down"); e.hit("C", 240); e.hit("Start", 240); e.hit("Down"); e.hit("Down"); e.hit("Down")
def movsel(e):
    e.title(); e.poke(0x0602C150, b"\0\1"); e.tap("Down", 25); e.tap("C", 500); e.film(30)
    for i in range(3): e.hit("Down", 30)
    e.hit("C", 300)
    for i in range(3): e.hit("Down", 40)
    for i in range(12): e.hit("C", 60, 15)
    for i in range(3): e.hit("Right", 90)
    e.hit("C", 300)
def brief(e, m=1, tries=0):
    """situation report: every page is filmed until it is complete"""
    e.game(m, tries); e.film(240)
    for i in range(40):
        if e.sees("How do you want to equip?"): return
        e.hit("C", 200, 40)
    raise RuntimeError("equipment screen not reached")
def auto(e, m=1):
    brief(e, m); e.hit("C", 500)
    for i in range(6):
        if e.sees("How do you want to set up?"): break
        e.hit("C", 200)
    e.hit("C", 1200, 40)
def gear(e):
    """by hand: all 16 weapons with their data line, then the ammunition page and two slots"""
    brief(e); e.hit("Right", 30); e.hit("C", 150); e.hit("C", 200)
    for i in range(16): e.film(420, 30); e.hit("Right", 30)
    for b in "C Down Right Right Right C C Start".split(): e.hit(b, 150)
    for b in "C C C".split(): e.hit(b, 150)
def ammo(e):
    """by hand: the ammunition page of every weapon, then equip a few until the load is enough or too heavy"""
    brief(e); e.hit("Right", 30); e.hit("C", 150); e.hit("C", 200); e.hit("Down", 90)
    for i in range(16): e.hit("Right", 100)
    for i in range(7):
        e.hit("C", 200)
        if i % 2: e.hit("Up" if i > 3 else "Down", 40)
        e.hit("Down", 40); e.hit("C", 200); e.hit("Down", 60)
    e.hit("C", 200); e.hit("Start", 200)
def tactics(e):
    brief(e); e.hit("C", 500)
    for i in range(6):
        if e.sees("How do you want to set up?"): break
        e.hit("C", 200)
    e.hit("Right", 30); e.hit("C", 150); e.hit("Start", 150)
    for b in "C Down C Start C B B Down C Down C C Up C B B Down C C C Start".split(): e.hit(b, 110)
def finish(e, m):
    e.mission(m); e.film(30)
    for k in range(3):
        e.poke(0x0602C102, b"\0\0"); e.step(20)
        if e.mem(0x0602C114, 2) == b"\xfc\x18": break
        e.tap("Start", 20)
def after(e, sc, skip, pick=None):
    """from the end of the mission to the rank; sc None = failed, pick 0-4 = which advice text (G-K) the game's random call returns"""
    p = lambda: sc is not None and e.poke(0x0602C110, struct.pack(">3h", 0, 0, sc))
    for i in range(12): p(); e.step(20)
    for i in range(80):
        if e.on(1): break
        p(); e.step(10)
    if pick is not None:
        for i in range(20):
            if e.mem(0x0606D01C, 2) == b"\x43\x0b": e.poke(0x0606D01C, bytes([0xE0, pick])); break     # jsr @r3 -> mov #pick,r0
            e.step(5)
    if not skip: e.film(4200, 30)
    for i in range(45):                              # the results menu ends every evaluation; after a loss the briefing follows
        if e.sees("Retry"): e.film(60); break
        if sc is None and i > 15: break
        e.hit("C", 240, 40)
def ev(e, m, sc): finish(e, m); after(e, sc, False)
def ranks(e, name, L):
    """the same ending of mission 1 with other scores"""
    finish(e, 1); e.save("tour_" + name)
    for sc, k in L: e.load("tour_" + name); after(e, sc, True, k)
def save(e):
    finish(e, 1); after(e, 95, True)
    
    e.hit("Down", 60)                                # from Next Mission to SAVE
    for i in range(2):
        for k in range(8):
            if e.sees("Save your data?", "Save the new data?"): break
            e.hit("C", 120)
        e.film(60); e.hit("C", 300); e.hit("C", 200)
def music(e):
    e.title(); e.tap("Down", 25); e.tap("C", 500); e.hit("Down", 30); e.hit("Down", 30); e.hit("C", 300)
    e.film(150); [e.hit(b, 120) for b in "Right Up C C Right C Up C C Down C".split()]
def guns(e):
    """the HUD plate of every gun that automatic equipping gives"""
    e.mission(1); e.film(30)
    for i in range(6): e.hit("X", 90)
def heavy(e):
    """fill every slot by hand with a heavy gun until the weight limit is passed"""
    brief(e); e.hit("Right", 30); e.hit("C", 150)
    for i in range(9):
        e.hit("C", 200)
        for k in range(8 + i % 3): e.hit("Right", 40)
        e.hit("C", 120); e.hit("C", 120); e.hit("Down" if i % 3 != 2 else "Right", 60)
    e.hit("Start", 200); e.hit("C", 200)
def sv(e, k):
    e.step(700)
    for i in range(60):
        if e.mem(0x06059FAA, 2) == b"\0\1": break
        e.step(1)
    for j in range(1 if k in (8, 12) else 3): e.poke(0x06059FAE, bytes([0, 3 if k in (8, 12) else k])); e.step(1)
    if k in (8, 12): e.step(200); e.poke(0x06059FAE, bytes([0, k])); e.poke(0x06059FC0, b"\0\0")
    e.film(300, 60)
def run(n):
    t = time.time(); e = T(n)
    try:
        if n[:2] == "ev": m, sc = n[2:].split("_"); ev(e, int(m), int(sc))
        elif n[:2] == "sv": sv(e, int(n[2:]))
        elif n[:4] == "auto": auto(e, int(n[4:] or 1))
        elif n[:5] == "brief": brief(e, *map(int, n[5:].split("_")))
        elif n in RANKS: ranks(e, n, RANKS[n])
        elif n in ("m1", "m2", "m3"): e.mission(int(n[1])); e.film(30); e.save("n_g" + n[1])
        else: globals()[n](e)
    except Exception as x: return n, e.k, "ERROR %r" % x
    finally: e.quit()
    return n, e.k, "%.0f s" % (time.time()-t)
RANKS = {"rank%d" % k: [(k, None)] for k in (85, 55, 40, 25, 10, -10)}; RANKS.update(advice1=[(None, k) for k in (0, 1, 2)], advice2=[(None, k) for k in (3, 4)])
ALL = list(RANKS) + ["ev1_95", "ev2_70", "ev3_95", "gear", "ammo", "heavy", "guns", "music", "save", "tactics", "auto", "auto2", "auto3", "brief1_3", "brief1_5", "brief2_3", "brief2_5", "brief3_3", "brief3_5", "options", "movsel", "boot", "m1", "m2", "m3"] + ["sv%d" % k for k in (1, 3, 6, 8, 12)]
if __name__ == "__main__":
    with ThreadPoolExecutor(6) as p:
        for r in p.map(run, sys.argv[1:] or ALL): print(*r, flush=True)
