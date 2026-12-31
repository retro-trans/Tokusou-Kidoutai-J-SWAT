"""English versions of the picture text. All edits are made on the decoded index/RGB555 arrays and written back in place
(same size, same palette).   images.py [OUT.png]  -> preview sheet of every changed picture
Text comes from work/translation/en/images.json."""
import functools, json, os, struct, sys
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw
import pix, rlz, tr, vwf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = R + "/work/source/files/IROIRO/"
T = tr.load("images")
class Pic:
    """One picture inside a file; .a = editable array (palette index, or RGB555 word)"""
    def __init__(s, file, k): s.f = file; s.k = k; s.a = None
class File:
    def __init__(s, name):
        s.name = name; s.arc = None
        if "_rlz/" in name:
            s.arc, e = name.split("_rlz/"); s.entry = e[3:]
        s.d = bytearray(open(F + name, "rb").read()); s.p = {}
        s.r = pix.records(s.d) if s.d[:3] == b"PIX" else None
    def geom(s, k):
        if s.r is None: w, h = struct.unpack(">HH", s.d[2:6]); return (0x28, w, h, 6) if s.d[:2] == b"DC" else (0x20, w, h, 518)
        m, w, h, off = s.r[k]
        if s.d[:9] == b"PIX&PALET" and m != 0x28: off += 32 if m < 0x18 else 512
        return m, w, h, off
    def __getitem__(s, k):
        if k not in s.p:
            m, w, h, off = s.geom(k)
            if m == 0x28: a = np.frombuffer(bytes(s.d[off:off+w*h*2]), ">u2").reshape(h, w).astype(int)
            else: a = pix.idx(bytes(s.d[off:off+w*h*(4 if m < 0x18 else 8)//8]), w, h, 4 if m < 0x18 else 8).astype(int)
            s.p[k] = a.copy()
        return s.p[k]
    def raw(s, k):
        p = s.p.pop(k, None); a = s[k].copy()
        if p is not None: s.p[k] = p
        return a
    def save(s):
        for k, a in s.p.items():
            m, w, h, off = s.geom(k)
            if m == 0x28: b = a.astype(">u2").tobytes()
            elif m < 0x18: v = a.reshape(-1, 2); assert a.max() < 16; b = (v[:, 0] << 4 | v[:, 1]).astype("u1").tobytes()
            else: b = a.astype("u1").tobytes()
            s.d[off:off+len(b)] = b
        return bytes(s.d)
    def view(s, k, pal=None):
        t = File.__new__(File); t.__dict__.update(s.__dict__); m, w, h, off = s.geom(k); a = s[k]
        if m == 0x28: return Image.fromarray(np.stack([((a >> q) & 31)*255//31 for q in (0, 5, 10)], -1).astype("u1"), "RGB")
        if s.r is not None and s.d[:9] == b"PIX&PALET": n = 32 if m < 0x18 else 512; pal = pix.pal(bytes(s.d[off-n:off]))
        return pix.paint(a, pal or pix.grey(256 if m >= 0x18 else 16))
GLOW = {14:2236,15:1178,17:8533,18:8534,19:2234,24:8568,25:3358,28:10680,29:8565,30:3355,33:9621,35:5502,36:4409,37:3354,38:3388,39:11734,40:10677,45:5500,47:4443,48:3386,49:11733,51:5356,52:10712,55:6555,56:5498,58:5534,59:4441,60:4442,61:11768,62:10711,64:9654,67:8670,68:7611,69:7614,70:6590,72:4440,77:8666,80:6588,81:6590,86:7646,87:5494,91:11765,93:7538,128:10942,140:12030,145:12062,153:13150,157:14206,167:15326,172:14302}     # palette index -> RGB555 of the PLAY button (OPTION.2ND 99, 100), read from the screen
CAP = 9                                                                 # capital height of Fusion Pixel 12px; row 0 of a glyph is empty above it
@functools.lru_cache(None)
def mask(s, z=1, track=1, bold=False):
    """text -> bool array of 12*z rows: Fusion Pixel at z times its native size (whole numbers only, so the pixels stay square).
    bold = double strike: every letter drawn twice, one pixel apart, for plates and lit buttons whose Japanese lettering was heavy"""
    s = vwf.clean(s); W, G = vwf.font("sub"); col = []
    for c in s:
        w = W[ord(c)-32]; g = np.array([[bool(r & 0x8000 >> x) for x in range(w)] for r in G[ord(c)-32]])
        if bold and c != " ": g = np.pad(g, ((0, 0), (0, 1))) | np.pad(g, ((0, 0), (1, 0)))
        col += [g, np.zeros((12, track-1), bool)]
    return np.concatenate(col, 1)[:, :-track].repeat(z, 0).repeat(z, 1)
def fit(s, w, z=1, track=1, bold=False):
    """The largest size up to z that fits w pixels"""
    for q in range(z, 0, -1):
        if mask(s, q, track, bold).shape[1] <= w: return mask(s, q, track, bold)
    raise ValueError("%r is %d px, limit %d" % (s, mask(s, 1, track, bold).shape[1], w))
def put(a, m, x, y, ink, shadow=None, outline=None):
    H, W = a.shape; h, w = m.shape; p = np.zeros((H+4, W+4), bool); x = int(x); y = int(y)
    ys = max(0, -y-1); m = m[ys:]; y += ys; m = m[:H-y+1]
    p[y+2:y+2+m.shape[0], x+2:x+2+w] = m[:, :W+2-x]
    if outline is not None:
        o = np.zeros_like(p)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): o |= np.roll(p, (dy, dx), (0, 1))
        a[(o & ~p)[2:-2, 2:-2]] = outline
    if shadow is not None: a[(np.roll(p, (1, 1), (0, 1)) & ~p)[2:-2, 2:-2]] = shadow
    a[p[2:-2, 2:-2]] = ink
def text(a, s, box, ink, z=1, shadow=None, outline=None, align="c", track=1, bold=False):
    if not s: return
    x0, y0, x1, y1 = box; m = fit(s, x1-x0, z, track, bold); z = m.shape[0]//12
    x = x0 if align == "l" else x1-m.shape[1] if align == "r" else x0 + (x1-x0-m.shape[1])//2
    put(a, m, x, y0 + (y1-y0-CAP*z+(y1-y0 > 12))//2 - z, ink, shadow, outline)      # centred on the capitals, so descenders do not push labels up
def smear(a, box, donor):
    """Fill a box with the columns x in `donor` of the same rows (mirrored tiling): keeps brushed-metal lines"""
    x0, y0, x1, y1 = box; d0, d1 = donor; t = np.concatenate([a[y0:y1, d0:d1], a[y0:y1, d0:d1][:, ::-1]], 1)
    n = x1-x0; a[y0:y1, x0:x1] = np.tile(t, (1, n//t.shape[1]+1))[:, :n]
def clean(fl, ks, ban, margin=None):
    """Background shared by sibling labels: per pixel the most frequent value that is not a text colour, else the nearest in the row"""
    A = np.stack([fl.raw(k) for k in ks]); n, h, w = A.shape; bg = -np.ones((h, w), int)
    ok = set(np.unique(A)) - set(ban) if margin is None else set(np.unique(A[:, :, margin[0]:margin[1]])) - set(ban)
    for y in range(h):
        for x in range(w):
            c = Counter(v for v in A[:, y, x].tolist() if v in ok)
            if c: bg[y, x] = c.most_common(1)[0][0]
        g = np.nonzero(bg[y] >= 0)[0]
        for x in np.nonzero(bg[y] < 0)[0]: bg[y, x] = bg[y, g[np.abs(g-x).argmin()]]
    return bg
def clean_glow(fl, ks, ink):
    """Background of symmetric glowing buttons: only pixels that do not touch lettering count; holes come from the mirrored side"""
    A = np.stack([fl.raw(k) for k in ks]).astype(int); n, h, w = A.shape; H = np.pad(A == ink, ((0, 0), (1, 1), (1, 1))); near = np.zeros(A.shape, bool)
    for dy in range(3):
        for dx in range(3): near |= H[:, dy:dy+h, dx:dx+w]
    bg = -np.ones((h, w), int)
    for y in range(h):
        for x in range(w):
            c = Counter(A[~near[:, y, x], y, x].tolist())
            if c: bg[y, x] = c.most_common(1)[0][0]
    out = bg.copy(); have = np.argwhere(bg >= 0)
    for y, x in np.argwhere(bg < 0):
        m = [v for v in (bg[y, w-1-x], bg[h-1-y, x], bg[h-1-y, w-1-x]) if v >= 0]
        out[y, x] = m[0] if m else bg[tuple(have[((have-(y, x))**2).sum(1).argmin()])]
    return out
def edit(files):
    def f(n): return files.setdefault(n, File(n)) if n not in files else files[n]
    # --- shared message strips and buttons
    for name, ks in (("DATA_rlz/00_DATA.1ST", range(41, 52)), ("BRIF_rlz/00_BRIF.1ST", range(39, 50))):
        fl = f(name); bg = clean(fl, ks, [v for v in range(256) if v not in (20, 21, 22, 23)])
        for k in ks: a = fl[k]; a[:] = bg; text(a, T[name][str(k)], (4, 0, 204, 16), 4, shadow=255)
    fl = f("DATA_rlz/00_DATA.1ST")
    for k in range(12, 28): a = fl[k]; a[:] = 24; text(a, T["weapons"][k-12], (3, 0, 101, 16), 234, bold=True, shadow=51)
    for name, ks, dark in (("DATA_rlz/00_DATA.1ST", range(32, 36), (32, 34)), ("BRIF_rlz/00_BRIF.1ST", range(54, 58), (55, 57))):
        fl = f(name)
        for k in ks:
            a = fl[k]; a[2:14, 3:101] = 56
            text(a, T[name][str(k)], (6, 0, 98, 15), 33 if k in dark else 38)
    fl = f("DATA_rlz/00_DATA.1ST")
    for k in range(52, 56): a = fl[k]; a[3:15, 5:54] = 24; text(a, T["DATA_rlz/00_DATA.1ST"][str(k)], (5, 2, 54, 15), 73)
    J = T["DATA_rlz/00_DATA.1ST"]
    a = fl[36]; a[3:22, 10:75] = 2; text(a, J["36"], (10, 3, 75, 21), 255)
    for k in range(37, 41):
        a = fl[k]; a[11:24, 22:49] = 149; text(a, "Load", (22, 9, 49, 26), 236, bold=True)
        a[29:38, 37:80] = 255; text(a, J[str(k)], (37, 28, 80, 40), 234)
    a = fl[57]; a[4:26, 31:126] = 2; text(a, T["mode"]["DATA0"], (33, 4, 124, 27), 255, bold=True)
    a = fl[60]; box = a[5:18, 7:88]; teal = 165; box[:] = 255; text(a, J["60"], (8, 5, 88, 18), teal)
    for k, bgc, ink, sh in ((76, 0, 38, 55), (77, 0, None, None)):
        a = fl[k]; v = Counter(a[7:25, 8:72].ravel().tolist())
        if ink is None: q = [c for c, _ in v.most_common(6) if c != bgc]; sh, ink = q[0], q[1]
        a[5:27, 5:75] = bgc; text(a, J[str(k)], (7, 5, 73, 27), ink, bold=True, outline=sh)
    # --- "MODE" title plates (RGB555)
    for name, k, key in (("BRIF_rlz/00_BRIF.1ST", 0, "BRIF0"), ("BRIF_rlz/00_BRIF.1ST", 58, "BRIF58"), ("DATA_rlz/00_DATA.1ST", 0, "DATA0"), ("DATA_rlz/00_DATA.1ST", 1, "DATA1"), ("LAST_rlz/00_HYOUKA.DG2", 0, "HYOUKA")):
        a = f(name)[k]; bg = int(Counter(a[6:27, 31:125].ravel().tolist()).most_common(1)[0][0])
        a[4:28, 32:126] = bg; text(a, T["mode"][key], (33, 5, 125, 28), 0x94A5, bold=True)
    # --- equipment panels (RGB555)
    a = f("DATA_rlz/00_DATA.1ST")[0]; W = 0xEF7B; K = 0x94A5
    for y, s, x1 in ((101, "p0a", 257), (117, "p0b", 260), (133, "p0c", 249), (149, "p0d", 249)):
        smear(a, (198, y, x1+1 if x1 > 255 else 250, y+13), (195, 198)); text(a, T["panel"][s], (199, y, x1, y+13), W, shadow=K, align="l")
    a = f("DATA_rlz/00_DATA.1ST")[1]
    for i, s in enumerate(("p1a", "p1b", "p1c", "p1d", "p1e", "p1f")):
        y = 67 + 16*i - (i > 3); x1 = 243 if i < 1 else 244 if i < 2 else 245 if i < 4 else 253
        old = a[y:y+12].copy(); smear(a, (212, y, x1, y+12 if i > 3 else y+11), (211, 212))
        if i < 2:                                                       # sprite 78 covers this row on the ammunition page: same plate, other words
            o = f("DATA_rlz/00_DATA.1ST")[78]; q = a.copy(); smear(q, (299, y, 312, y+12), (297, 299)); v = y - 64
            for c0, c1 in ((3, 45), (89, 107)): o[v:v+12, c0:c1] = q[y:y+12, 208+c0:208+c1] | 0x8000
            text(o, ("AMMO", "QTY")[i], (5, v, 45, v+12), 0xFFFF, shadow=K, align="l"); text(o, ("rds", "pcs")[i], (89, v, 107, v+12), 0xFFFF, shadow=K)
        text(a, T["panel"][s], (213, y, 256, y+12), W, shadow=K, align="l")
    a[116:127, 299:311] = a[100:111, 299:311]; smear(a, (299, 116, 311, 127), (297, 299)); text(a, "rd", (298, 115, 313, 127), W, shadow=K)
    # --- squad list, set-up tags, roof
    fl = f("BRIF_rlz/01_BRIF.2ND"); a = fl[3]; a[11:25, 4:51] = 127; text(a, T["squads"], (5, 10, 50, 26), 94)
    a8 = fl[8]; a8[84:100, 214:246] = 255; text(a8, T["roof"], (200, 82, 260, 102), 1)
    fl = f("BRIF_rlz/00_BRIF.1ST"); a = fl[20]; t = fl.raw(20)[12:24, 5:50]; ink = Counter(t.ravel().tolist()).most_common(2)
    a[11:25, 4:51] = 127; text(a, T["squads"], (5, 10, 50, 26), 94)
    for k in range(26, 30): a = fl[k]; a[7:21, 51:93] = 57; text(a, T["setup"], (51, 6, 92, 22), 125)
    # --- options
    fl = f("OPTION.2ND"); J = T["OPTION.2ND"]
    for ks, ban in ((range(73, 84), (249,)), (range(85, 96), (249,))):
        bg = clean_glow(fl, ks, ban[0])
        for i, k in enumerate(ks): a = fl[k]; a[:] = bg; text(a, T["movies"][i], (5, 0, 107, 32), 249, bold=True)
    for ks, ink in ((range(12, 18), 9), (range(18, 24), 14)):
        base = [fl.raw(k) for k in ks]; bg = np.stack(base)
        if ink == 9: b = np.full((16, 80), 127); b[0:3] = np.stack([Counter(bg[:, y].ravel().tolist()).most_common(1)[0][0] for y in range(3)])[:, None]; b[:, 0] = bg[0][:, 0]
        else:                    # lit frame: columns share one shade
            col = [Counter(v for v in bg[:, :, x].ravel().tolist() if v != ink).most_common(1)[0][0] for x in range(80)]
            col[65:67] = [col[64]]*2                                   # hidden behind lettering in every label
            b = np.array([[bg[0, y, x] if (bg[:, y, x] == bg[0, y, x]).all() and bg[0, y, x] in col[max(0, x-1):x+2] else col[x] for x in range(80)] for y in range(16)]); b[:, 0] = bg[0][:, 0]
        for i, k in enumerate(ks): a = fl[k]; a[:] = b; text(a, T["keys"][i], (2, 0, 78, 16), ink)
    # flip-board frames: rows 1-7 of the top half and 1-6 of the bottom half are visible, row 0 of the bottom half is the hinge.
    # The label is parted at the hinge (5 rows above, 6 below), so no row of a letter is hidden behind it.
    top = [fl.raw(k)[7] for k in range(24, 40, 2)]; hinge = np.array([min(Counter(t[x] for t in top).items(), key=lambda c: (c[0] not in (2, 72), -c[1]))[0] for x in range(80)])
    for i in range(6):
        m = mask(T["keys"][i])[1:]; x0 = (80-m.shape[1])//2
        for j, (y, z) in enumerate(((3, m[:5]), (1, m[5:]))):
            a = fl[24+2*i+j]; r = 7*j; a[r] = [Counter(fl.raw(24+2*q+j)[r, x] for q in range(6)).most_common(1)[0][0] for x in range(80)]
            a[1:7, 1:79] = 136
            if j == 0: a[7] = hinge
            a[y:y+len(z), x0:x0+m.shape[1]][z] = 13
    for k in (36, 37, 38, 39): fl[k][1:7, 1:79] = 136
    for k in (36, 38): fl[k][7] = hinge
    a = fl[42]; a[1:3, 4:76] = 81; a[3:16, 4:76] = 190; text(a, T["unused"], (3, 0, 77, 16), 13)
    for k, s, ink in ((43, "PLAY", 86), (44, "STOP", 34)): a = fl[k]; a[2:46, 2:126] = 16; text(a, s, (4, 2, 124, 46), ink, 3)
    a = f("OPTION.1ST")[2]; a[2:46, 2:126] = 16; text(a, "PLAY", (4, 2, 124, 46), 86, 3)
    for k in (99, 100):                                             # glowing PLAY button: blend over the old lettering between clean columns
        a = fl[k]; r = a.copy(); C = np.array(list(GLOW)); V = np.array([[(v >> q & 31) for q in (0, 5, 10)] for v in GLOW.values()], float)
        mine = np.isin(C, np.concatenate([r[:, :20], r[:, 39:59], r[:, 77:]], 1)); C = C[mine]; V = V[mine]; rgb = lambda y, xs: np.mean([V[C == r[y, x]][0] for x in xs if r[y, x] in C], 0)
        for y in range(16):
            for x0, x1 in ((20, 39), (59, 77)):
                p, q = rgb(y, range(x0-4, x0)), rgb(y, range(x1, x1+4))
                for x in range(x0, x1): t = (x-x0+1)/(x1-x0+1); a[y, x] = C[np.abs(V - (p*(1-t)+q*t)).sum(1).argmin()]
        text(a, "PLAY", (8, 0, 88, 16), 249, track=3)
    f("OPTION.1ST")[3][:] = fl[73]                                  # the same first title again
    a = fl[0]; blk = 0x8000                                         # exit sign: big "EX" (sprite 9 lights it) + "IT"
    for y in range(166, 214): a[y, 202:(243 + (y-165)*29//21 if y < 187 else 320)] = blk
    m = mask("EX", 3, bold=True); m = m[m.any(1)]; put(a, m, 204, 212-m.shape[0], 0xF39C)
    n = mask("IT", 3, bold=True); n = n[n.any(1)]; put(a, n, 204 + m.shape[1] + 3, 212-n.shape[0], 0xF39C)
    s9 = fl.raw(9); hit = np.argwhere(s9 != 0); a9 = fl[9]; a9[:] = 0
    put(a9, m, 4, 45-m.shape[0], 66, outline=226)
    # --- after-mission menus
    fl = f("LAST.3RD"); L = T["LAST.3RD"]
    def ink_of(z, bgv): return next(c for c, _ in Counter(z.ravel().tolist()).most_common() if c not in bgv)
    r19 = fl.raw(19); sv = r19[26:38, 20:90]; dim = 17
    for k, s in ((19, L["next"]), (20, None)):
        a = fl[k]
        if s: a[2:14, 2:102] = 27; text(a, s, (4, 0, 100, 16), dim)
        a[2:14, 122:222] = 27; text(a, L["retry"], (124, 0, 220, 16), dim)
        a[2:14, 2:102][a[2:14, 2:102] == 127] = 27 if s else 127
    lit = ink_of(fl.raw(23)[3:13, 4:100], (27,))
    for k, s in ((21, L["next"]), (22, L["retry"])): a = fl[k]; a[2:14, 2:102] = 27; text(a, s, (4, 0, 100, 16), 16)
    for k, s in ((34, L["save"]), (35, L["savenew"])):
        a = fl[k]; r = fl.raw(k); w = a.shape[1]; a[:20] = 0; text(a, s, (4, 0, w-4, 17), 2, outline=127)
    # --- opening
    fl = f("OPEN_rlz/00_OPEN.BG"); a = fl[0]; a[:] = 0
    b = open(R + "/work/build/title_still.bin", "rb").read(); o = fl.r[3][3]; assert len(b) == 320*224*4; fl.d[o:o+len(b)] = b     # made by title.py
    for i, s in enumerate(T["fiction"]): text(a, s, (8, 88+18*i, 312, 106+18*i), 2, outline=1)
    a = fl[2]; a[:] = 0
    for y, s in T["opening"]: text(a, s, (6, y-8, 306, y+8), 15, outline=1)
    # --- tickers
    def ticker(fl, x, s, end):
        m = mask(s); w = m.shape[1]
        if x + w > end: raise ValueError("ticker %r: %d > %d" % (s, x+w, end))
        for i in range(x//256, (x+w-1)//256+1):
            c = m[:, max(0, i*256-x):(i+1)*256-x]; put(fl[i+1], c, max(0, x-i*256), 4, 1)
    fl = f("DATA_rlz/01_SCROLL.DAT")
    for k in range(1, 62): fl[k][:] = 0
    for (a0, a1), s in T["weapon_info"]: ticker(fl, (a0-1)*256+4, s, a1*256)
    for name, n, key in (("LAST_rlz/04_LAST.1ST", 27, "news1"), ("LAST_rlz/05_LAST.2ND", 30, "news2")):
        fl = f(name)
        for k in range(1, n+1): fl[k][:] = 0
        P = T[key]
        for i, (x, s) in enumerate(P): ticker(fl, x, s, P[i+1][0]-12 if i+1 < len(P) else n*256)
    # --- mission tags
    fl = f("GAME_rlz/00_GAME.DAT")
    for k, s in ((36, "RESCUED"), (37, "ARRESTED")):
        a = fl[k]; a[3:77, 3:29] = 7; m = fit(s, 72, bold=True); m = m[m.any(1)]; m = np.rot90(m, -1); put(a, m, (32-m.shape[1])//2, (80-m.shape[0])//2, 1)
    # --- backup-memory screens
    for n in range(1, 8):
        a = f("SAVE%02d.DG2" % n)[0]; S = T["save%d" % n]
        for b in S["clear"]: a[b[1]:b[3], b[0]:b[2]] = b[4] if len(b) > 4 else 0x8000
        for x0, y0, x1, y1, s in S.get("buttons", []):
            a[y0:y1, x0:x1] = int(Counter(a[y0:y1, x0:x1].ravel().tolist()).most_common(1)[0][0]); text(a, s, (x0, y0, x1, y1), 0x801B)
        for x0, y0, x1, h, px, al, lines in S["text"]:
            for i, s in enumerate(lines): text(a, s, (x0, y0+i*h, x1, y0+i*h+h), 0x801B, align=al)
def files():
    d = {}; edit(d); return d
def apply(arc, out):
    import hud; hud.apply(arc)
    for n, fl in files().items():
        b = fl.save()
        if fl.arc: arc.setdefault(fl.arc + ".RLZ", {})[fl.entry] = b
        else: out["IROIRO/" + n] = b
def preview(out):
    P = {}
    for n in ("DATA", "OPTION"):                     # colours captured from a running game (512 bytes of CRAM); without them the sheet is grey
        p = R + "/work/source/pal/%s.pal" % n; P[n] = pix.pal(open(p, "rb").read() if os.path.exists(p) else b"".join(struct.pack(">H", (i >> 3)*0x421) for i in range(256)))
    P["LAST"] = pix.pal(open(F + "LAST_rlz/07_SATEI.PAL", "rb").read()); ims = []
    for n, fl in files().items():
        key = "LAST" if n == "LAST.3RD" else "OPTION" if n.startswith("OPTION") else "DATA"
        for k in sorted(fl.p): ims.append(("%s %d" % (n.split("/")[-1], k), fl.view(k, P[key])))
    W = 1320; x = y = h = 0; S = Image.new("RGB", (W, 4400), (60, 0, 90)); D = ImageDraw.Draw(S)
    for n, i in ims:
        if x + i.width > W: x = 0; y += h + 14; h = 0
        D.text((x, y), n[-22:], fill=(255, 255, 0)); S.paste(i, (x, y+12)); x += max(i.width, 60) + 6; h = max(h, i.height)
    S.crop((0, 0, W, y+h+14)).save(out); print(len(ims), "pictures", y+h)
if __name__ == "__main__": preview(sys.argv[1] if len(sys.argv) > 1 else R + "/work/build/images.png")
