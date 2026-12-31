"""English mission HUD (GAME.RLZ/PANEL10.2D).  hud.py [OUT.png] -> preview.
The planes are edited as pixels, then cut back into 8x8 cells. Unchanged cells keep their number; the file may not grow."""
import functools, os, struct, sys
import numpy as np
from collections import Counter
import panel, vwf
from images import fit, mask, put
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BG = 159; INK = 1
G = {"A":"0110 1001 1111 1001 1001","B":"1110 1001 1110 1001 1110","C":"0111 1000 1000 1000 0111","D":"1110 1001 1001 1001 1110","E":"111 100 110 100 111","F":"111 100 110 100 100",
"G":"0111 1000 1011 1001 0111","H":"1001 1001 1111 1001 1001","I":"1 1 1 1 1","J":"001 001 001 101 010","K":"1001 1010 1100 1010 1001","L":"100 100 100 100 111","M":"10001 11011 10101 10001 10001",
"N":"1001 1101 1011 1001 1001","O":"0110 1001 1001 1001 0110","P":"1110 1001 1110 1000 1000","Q":"0110 1001 1001 1010 0101","R":"1110 1001 1110 1010 1001","S":"0111 1000 0110 0001 1110","T":"111 010 010 010 010",
"U":"1001 1001 1001 1001 0110","V":"101 101 101 101 010","W":"10001 10001 10101 11011 10001","X":"101 101 010 101 101","Y":"101 101 010 010 010","Z":"111 001 010 100 111","-":"000 000 111 000 000"," ":"0 0 0 0 0",
"0":"010 101 101 101 010","1":"01 11 01 01 01","2":"110 001 010 100 111","3":"110 001 010 001 110","4":"101 101 111 001 001","5":"111 100 110 001 110","6":"011 100 110 101 010","7":"111 001 010 010 010","8":"010 101 010 101 010","9":"010 101 011 001 110"}
@functools.lru_cache(None)
def tiny(s, slope=0):
    """5-pixel capitals; slope = pixels the line falls (+) or rises (-) per 100"""
    col = []
    for c in s: col += [np.array([[int(b) for b in r] for r in G[c].split()], bool), np.zeros((5, 1), bool)]
    m = np.concatenate(col[:-1], 1)
    if not slope: return m
    w = m.shape[1]; dy = [round(slope*x/100) for x in range(w)]; lo = min(dy); o = np.zeros((5+max(dy)-lo, w), bool)
    for x in range(w): o[dy[x]-lo:dy[x]-lo+5, x] = m[:, x]
    return o
# name on the plate, class line. Order = plates left to right, top to bottom
GUN = [("Nautilus","TYPE 5 HANDGUN A"),("Gargoyle","TYPE 12 HANDGUN B"),("Archelon","TYPE 7 HANDGUN C"),("Burst Siz","TYPE 0 AUTO PISTOL MOD"),("Beagle","TYPE 90 AUTO PISTOL"),("Power Gallock","TYPE 6 AUTO PISTOL"),
("Mad Eagle","TYPE 8 AUTO PISTOL"),("Magna Shot","TYPE 2 AUTO RIFLE MOD"),("Red Eye","TYPE 47 AUTO RIFLE"),("Needle Nose","TYPE 96 AUTO RIFLE"),("Riot","TYPE 3 10-GAUGE SHOTGUN"),("Tomahawk","TYPE 2 10-GAUGE SHOTGUN"),
("Big Revolver","TYPE 5 12-GAUGE SHOTGUN"),("Gun Pointer","TYPE 98 SNIPER RIFLE"),("Garden Snipe","TYPE 1 SNIPER RIFLE A"),("Seven Getter","TYPE 77 AUTO PISTOL")]
TXT = (1, 2, 3, 4, 5, 6, 7, 143, 175, 191, 223, 239, 252, 253, 254, 255)
def swap(q, box, fn, need=.85):
    """Apply fn to every copy of the patch `box` on the plane"""
    x0, y0, x1, y1 = box; t = q[y0:y1, x0:x1].copy(); h, w = t.shape
    v = np.lib.stride_tricks.sliding_window_view(q, (h, w)); hit = np.argwhere((v == t).mean((2, 3)) >= need)
    for y, x in hit.tolist(): fn(q[y:y+h, x:x+w])
    return len(hit)
def cen(a, m, box, ink=INK): x0, y0, x1, y1 = box; put(a, m, x0+(x1-x0-m.shape[1])//2, y0+(y1-y0-m.shape[0])//2, ink)
def row_bg(a, box, src): x0, y0, x1, y1 = box; a[y0:y1, x0:x1] = a[src, x0:x1][None]
def edit(P):
    a = P[0]; src0 = a.copy()
    def tag(q, x, y):                              # inverse "weapon name" tag
        for r in range(10):
            for c in range(38):
                if q[y+r, x+c] == BG and not (c + 38 - 2) < 0:
                    if c < 27 + r//1*0 + 8 and c >= max(0, (r*2)//5 - 0) : q[y+r, x+c] = INK
        q[y:y+10, x:x+36][q[y:y+10, x:x+36] != INK] = INK
    # tag shape: light parallelogram, slanted left and right edges
    def shape(q, x, y, full):
        q[y:y+11, x:x+38] = BG
        for r in range(10): q[y+r, x+(0 if not full else r//2):x+34+(r+1)//3] = INK
        m = tiny("WEAPON"); put(q, m, x+(5 if full else 3), y+2, BG)
    a[16:25, 60:101][np.isin(a[16:25, 60:101], (2, 3, 4, 5, 253))] = BG
    shape(a, 62, 15, True); a[24, 100] = BG
    m = tiny("RDS", -27); 
    for y in range(20, 38):                        # tilted inverse box: flatten the kanji inside it
        for x in range(264, 280):
            if 21 + (280-x)*.27 <= y <= 33 + (280-x)*.27 and a[y, x] != 0 and 264 + (y-24)//4 <= x: a[y, x] = INK
    put(a, m, 265, 25, BG)
    for y in range(36, 47):
        for x in range(265, 281):
            if y > 34.5 + (281-x)*.27 and y < 46.5 - (x-266)*.05: a[y, x] = BG
    put(a, tiny("LEFT", -27), 267, 37, INK)
    row_bg(a, (15, 115, 31, 122), 114); cen(a, tiny("BPM"), (15, 115, 31, 122))
    row_bg(a, (281, 109, 305, 117), 121); cen(a, tiny("TIMER"), (281, 109, 305, 117))
    row_bg(a, (257, 128, 279, 135), 127); cen(a, tiny("TIME"), (257, 129, 279, 135))
    a[51:55, 229:252] = 0
    put(a, tiny("HEADING"), 230, 51, INK)
    a[191:198, 294:305] = BG                       # clock tag: one tilted light bar
    for x in range(281, 305):
        t = 185.5 + (x-282)*.2
        for y in range(183, 199):
            if t <= y <= t + 7.6 - max(0, x-300)*.1: a[y, x] = INK
    put(a, tiny("TIME", 20), 286, 188, BG)
    for q0, y, xs in ((a, 56, ((257, "S"),)), (P[1], 424, ((25, "S"), (97, "W"), (169, "N"), (241, "E"), (313, "S")))):
        for x, c in xs:
            q0[y:y+8, x-1:x+8] = BG; m = mask(c); m = m[m.any(1)]; m = np.delete(m, 2, 0); cen(q0, m, (x-1, y, x+8, y+8))     # the row is one cell high: 8 of 9 rows
    # the two dark fields beside COUNT: the number is the energy counter (0x0602C102), so the labels say so
    def dark(x0, y0, x1, y1, keep):
        z = a[y0:y1, x0:x1]; z[~np.isin(z, keep)] = 223
    dark(30, 182, 44, 194, ()); put(a, tiny("LIFE", -17), 30, 184, INK)
    for y in range(189, 210):                      # left field: stay clear of its slanted right edge
        for x in range(17, 28):
            if a[y, x] != 159 and a[y, x+1] != 159 or a[y, x] in TXT + (191,): a[y, x] = 223 if x < 23 + (y-187)*.75 else a[y, x]
    put(a, tiny("HP", -17), 17, 199, INK)
    # --- gun plates
    q = P[3]; src = q.copy(); blank = P[0]
    for i, (n, t) in enumerate(GUN):
        ox = i % 2*200; oy = i//2*40
        shape(q, ox, oy+7, False)
        bl = blank[8:48, 62:262]; q[oy+7:oy+12, ox+81:ox+200] = bl[7:12, 81:200]; q[oy+18:oy+33, ox+10:ox+200] = bl[18:33, 10:200]
        m = tiny(t); put(q, m, ox+190-m.shape[1], oy+7, INK)
        m = fit(n, 95); m = m[m.any(1)]; x0 = ox+164-m.shape[1]
        for r in range(13):                        # cut the stripes with a slant just left of the name
            y = oy+20+r; lim = x0-9+r//2; z = q[y, lim:ox+166]; k = np.arange(lim, ox+166) < ox + 163 - r*0
            z[np.isin(z, TXT) & k] = BG
        put(q, m, x0-2, oy+19+(14-m.shape[0])//2, INK)
    def letters(i, x0, x1): ox = i % 2*200; oy = i//2*40; return src[oy+12:oy+17, ox+x0:ox+x1].copy()
    EAGLE = letters(6, 103, 133); B = letters(12, 76, 84)
    q[92:97, 76:122] = BG; q[92:97, 76:84] = B; q[92:97, 85:115] = EAGLE
    ox, oy = 0, 280; k = [x for x in range(76, 152) if (np.isin(src[oy+12:oy+17, x], (BG,))).all()]
    PE = src[oy+12:oy+17, 138:150].copy(); q[oy+12:oy+17, 131:152] = BG; q[oy+12:oy+17, 131:134] = letters(12, 85, 88); q[oy+12:oy+17, 135:147] = PE
    # --- reticles
    def lab(s, box, bg=BG, need=True):
        def f(z): x0, y0, x1, y1 = box; z[y0:y1, x0:x1] = bg; cen(z, tiny(s), box)
        return f
    n = [swap(P[4], (75, 9, 104, 21), lab("AMMO", (0, 0, 29, 12)))]
    n += [swap(P[4], (64, 52, 98, 62), lab("NORMAL", (0, 0, 34, 10)))]
    n += [swap(P[5], (4, 30, 22, 39), lab("AUTO", (0, 0, 18, 9)))]
    n += [swap(P[6], (71, 17, 92, 28), lab("RDS", (0, 0, 21, 11)))]
    def shot(z): z[:] = 0; m = tiny("SHOT"); put(z, m, (z.shape[1]-m.shape[1])//2, 2, INK, outline=BG)
    n += [swap(P[6], (97, 31, 126, 42), shot)]
    n += [swap(P[7], (83, 9, 123, 19), lab("LONG RNG", (0, 0, 40, 10)))]
    P["count"] = n
    # --- digit strips that carry a piece of a changed label
    O = src0; hits = 0
    for yy in range(0, 224, 8):
        for xx in range(0, 320, 8):
            o = O[yy:yy+8, xx:xx+8]; w = a[yy:yy+8, xx:xx+8]; ch = o != w
            if not ch.any(): continue
            for t in (P[1], P[2]):
                T = t[:440].reshape(55, 8, 64, 8).transpose(0, 2, 1, 3); s_ = (T == o).mean((2, 3)); m = (T == o)[:, :, ch].mean(-1) if ch.any() else 0
                for r, c in np.argwhere((s_ > .7) & (m > .9)).tolist():
                    z = t[r*8:r*8+8, c*8:c*8+8]; z[ch & (z == o)] = w[ch & (z == o)]; hits += 1
    P["strip"] = hits
def encode(d, P):
    pn, cells, _ = panel.planes(d); s = panel.load(d); po = s[1][0]; co, cs = s[2]
    O = [panel.render(pn[i], cells) for i in range(8)]; pn2 = pn.copy(); out = cells.copy(); keep = {}; todo = []
    for i in range(8):
        for y in range(64):
            for x in range(64):
                n = P[i][y*8:y*8+8, x*8:x*8+8]; c = int(pn[i, y, x, 1]) >> 1
                if (n == O[i][y*8:y*8+8, x*8:x*8+8]).all(): keep.setdefault(cells[c].tobytes() if c < len(cells) else None, c)
                else: todo.append((i, y, x, n.tobytes()))
    free = [c for c in range(len(cells)) if cells[c].tobytes() not in keep]
    for i, y, x, b in todo:
        if b not in keep:
            if not free: raise ValueError("HUD needs more cells than the file holds")
            c = free.pop(0); out[c] = np.frombuffer(b, "u1").reshape(8, 8); keep[b] = c
        pn2[i, y, x, 1] = keep[b]*2 | int(pn[i, y, x, 1]) & 1
    r = bytearray(d); b = pn2.astype(">u2").tobytes(); r[po+16:po+16+len(b)] = b; b = out.tobytes(); r[co+16:co+16+len(b)] = b
    return bytes(r), len(todo), len(free)
def apply(arc):
    a = arc.setdefault("GAME.RLZ", {}); d = open(R + "/work/source/files/IROIRO/GAME_rlz/03_PANEL10.2D", "rb").read(); a["PANEL10.2D"] = encode(d, build(d)[0])[0]
def build(d):
    pn, cells, _ = panel.planes(d); P = {i: panel.render(pn[i], cells).copy() for i in range(8)}; O = {i: P[i].copy() for i in range(8)}
    edit(P); return P, O
if __name__ == "__main__":
    d = open(R + "/work/source/files/IROIRO/GAME_rlz/03_PANEL10.2D", "rb").read(); P, O = build(d)
    pal = panel.pal(open(R + "/work/emu/ram/jp_game1.cram", "rb").read()[512:1024]); print("reticle copies", P.pop("count"), "strip cells", P.pop("strip"))
    e, n, f = encode(d, P); print("changed cells", n, "free after", f); pn, cells, _ = panel.planes(e)
    assert all((panel.render(pn[i], cells) == P[i]).all() for i in range(8)); print("round trip ok")
    from PIL import Image
    S = Image.new("RGB", (1300, 1900), (90, 0, 90)); sh = lambda i, b, z: (lambda m: m.resize((m.width*z, m.height*z), 0))(panel.paint(P[i], pal).crop(b))
    S.paste(sh(0, (0, 0, 320, 224), 4), (0, 0)); S.paste(sh(3, (0, 0, 400, 320), 3), (0, 910)); out = sys.argv[1] if len(sys.argv) > 1 else R + "/work/build/hud.png"; S.save(out)
    S = Image.new("RGB", (1300, 1200), (90, 0, 90))
    for i in range(4, 8): S.paste(sh(i, (0, 0, 212, 130), 3), ((i % 2)*645, (i-4)//2*400))
    S.paste(sh(1, (0, 420, 350, 436), 3), (0, 800)); S.paste(sh(1, (0, 80, 160, 440), 1), (0, 850)); S.paste(sh(2, (0, 0, 416, 336), 1), (400, 850)); S.save(out[:-4] + "2.png")
