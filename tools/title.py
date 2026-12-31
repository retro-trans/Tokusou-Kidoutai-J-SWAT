"""English title logo: redraws the animated logo of JSTITLE.CPK and packs it as Cinepak with the original sound.
title.py -> work/build/JSTITLE.CPK and title_still.bin (+ work/ui/title_logo.png, frames compared side by side)
The logo is composed once (final position), then every frame of the original supplies its own movement, light and smoke."""
import glob, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import images, pix
from credits import load
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); Z = 8; W, H = 320, 224
SRC = R + "/work/source/files/FILM/JSTITLE.CPK"
BLACK = 10
# x offset, y offset of the sliding half (gold name + first letters) before the plate appears
MOVE = {2:(-95,140), 3:(-78,115), 4:(-78,115), 5:(-61,90), 6:(-44,65), 7:(-44,65), 8:(-27,40), 9:(-10,15), 10:(-10,15), 11:(7,-10), 12:(0,0), 13:(0,0), 14:(0,0),
        15:(40,0), 16:(40,0), 17:(80,0), 18:(120,0), 19:(120,0), 20:(80,0), 21:(40,0), 22:(40,0), 23:(0,0), 24:(0,0), 25:(0,0), 26:(0,0)}
# letters: polygons in screen pixels
T, B, S = 52.5, 113, 13.5                      # top, bottom, stroke
def letters():
    J = [[(126,41),(146,41),(139.5,T),(139.5,99),(125,B),(98,B),(108,99.5),(120,99.5),(126,93)]]
    D = [[(145,77),(159,77),(153.5,89.5),(139.5,89.5)]]
    S_ = [[(168,T),(196,T),(191,T+S-1),(176,T+S-1),(176,75),(188,75),(196,83),(196,104),(187,B),(160,B),(165,B-S+1),(182.5,B-S+1),(182.5,88),(170,88),(162.5,80.5),(162.5,58)]]
    W_ = [[(200,T),(213.5,T),(213.5,95),(219,88),(219,68),(230,68),(230,88),(235.5,95),(235.5,T),(249,T),(249,104),(241,B),(234,B),(224.5,102),(215,B),(208,B),(200,104)]]
    A_ = [[(261,T),(277,T),(284,60),(284,B),(270.5,B),(270.5,97),(266,97),(266,B),(252.5,B),(252.5,60)], [(266,65),(270.5,65),(270.5,85),(266,85)]]
    return J, D, S_, W_, A_
def shapes():
    """-> (first half, second half) as lists of (outer, holes...)"""
    s = .80                                    # the row above is drawn wider than the plate; squeeze it to leave room for the T
    f = lambda P: [[(107 + (x-98)*s, y) for x, y in p] for p in P]
    J, D, S_, W_, A_ = map(f, letters()); T_ = [[(257.5,T),(284,T),(278,T+S-1),(274,T+S-1),(274,B),(263,B),(263,T+S-1),(257.5,T+S-1)]]
    return [J, D], [S_, W_, A_, T_]
def mask(sh):
    m = Image.new("L", (W*Z, H*Z)); d = ImageDraw.Draw(m)
    for s in sh:
        for i, p in enumerate(s): d.polygon([(x*Z, y*Z) for x, y in p], fill=0 if i else 255)
    return m
def small(m): return np.asarray(m.resize((W, H), Image.BOX)).astype(float)[..., None]/255
def shift(a, dx, dy):
    o = np.zeros_like(a); h, w = a.shape[:2]
    o[max(0,dy):h+min(0,dy), max(0,dx):w+min(0,dx)] = a[max(0,-dy):h+min(0,-dy), max(0,-dx):w+min(0,-dx)]; return o
def grow(m, r): return m.filter(ImageFilter.MaxFilter(2*r+1))
def chrome(sh, ref):
    """-> colour, alpha of chrome letters; the gradient is read from the T-shaped stem of the original logo"""
    m = mask(sh); out = grow(m, Z//2+1); core = m.filter(ImageFilter.MinFilter(2*(Z+2)+1))
    g = np.median(ref[57:107, 258:263], 1); ys = np.clip(np.arange(H)-57, 0, 49); ramp = g[ys]
    for y in range(41, 57): ramp[y] = g[1]*(.75+.25*(y-41)/16)
    c = np.full((H, W, 3), (120., 124., 128.)); edge = small(m); inn = small(core)
    c = c*(1-edge) + np.array((236., 240., 243.))*edge
    c = c*(1-inn) + ramp[:, None]*inn
    return c, small(out)
def gold(ref, fg):
    """Two lines of rusty gold capitals; the rust is the nearest gold pixel of the original lettering"""
    m = Image.new("L", (W*Z, H*Z))
    for s, y in (("SPECIAL", 54), ("MOBILE UNIT", 73)):          # double-struck Fusion Pixel capitals, stretched to the 66x16 pixels of a line
        t = Image.fromarray(images.mask(s, bold=True)[1:1+images.CAP].astype("u1")*255); m.paste(t.resize((66*Z, 16*Z), 0), (38*Z, y*Z))
    ys, xs = np.nonzero(fg); col = ref[ys, xs]; c = np.zeros((H, W, 3))
    for y in range(50, 95):
        for x in range(34, 108): k = np.argmin((ys-y)**2*1.0 + (xs-x)**2); c[y, x] = col[k]
    return np.clip(c*1.35, 0, 255), small(m)
def blur(a, r):
    k = np.exp(-np.arange(-3*r, 3*r+1)**2/(2*r*r)); k /= k.sum(); p = 3*r
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, p, "edge"), k, "valid"), ax, a)
    return a
def light(f, ref, m, r=6):
    """Low-pass brightness of a frame against the last frame, looking only at pixels in m"""
    w = m.astype(float); lum = lambda a: a.sum(-1); return ((blur(lum(f)*w, r)+1e-3) / (blur(lum(ref)*w, r)+1e-3))[..., None]
def frames():
    t = tempfile.mkdtemp(); subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-map", "0:v", "-fps_mode", "passthrough", t + "/%03d.png"], check=True)
    fs = sorted(glob.glob(t + "/*.png")); a = [np.asarray(Image.open(f).convert("RGB")).astype(float) for f in fs]
    for f in fs: os.remove(f)
    os.rmdir(t); return a
def compose(F):
    ref = F[69]; bare = F[26]; oldfg = bare.max(-1) > 40; red = np.zeros((H, W), bool); red[93:104, 36:105] = True; red[104:114, 36:88] = True
    im = lambda b: Image.fromarray(b.astype("u1")*255); od = np.asarray(grow(im(oldfg), 2)) > 0; sh = od.copy()
    for k in range(1, 7): sh |= shift(od, k, min(k, 4))
    # --- the plate and the rock without the logo
    clean = ref.copy(); hole = sh & ~red; rng = np.random.default_rng(1)
    prof = np.median(ref[:, 272:283], 1); nz = ref[:, 272:283] - prof[:, None]
    for y in range(64, 98): prof[y] = prof[98 + (y*7) % 13]; nz[y] = nz[98 + (y*7) % 13]     # rows where the old logo reaches the edge
    for y in range(H):
        xs = np.nonzero(hole[y])[0]
        if not len(xs): continue
        if 48 <= y <= 116: n = nz[y]; run = np.repeat(n[rng.integers(0, 11, W//4+1)], 4, 0)[:W]; clean[y, xs] = prof[y] + run[xs]*.7
        else: clean[y, xs] = ref[y, np.where(xs < 200, xs+34, xs-34)]
    a, b = shapes(); gfg = np.zeros((H, W), bool); g = bare[52:92, 36:105]; gfg[52:92, 36:105] = (g[..., 0] > 110) & (g[..., 0] > g[..., 2]*1.5)
    gc, ga = gold(bare, gfg); ca, aa = chrome(a, bare); cb, ab = chrome(b, bare)
    rm = (red & oldfg)[..., None].astype(float)
    ca = ca*(1-ga) + gc*ga; aa = np.maximum(aa, ga); ca = ca*(1-rm) + bare*rm; aa = np.maximum(aa, rm)
    out = []; cov = np.maximum(aa, ab); shade = np.zeros((H, W, 1))
    nol = np.maximum(np.where(rm > 0, 0, aa), ab)
    for k in range(1, 6): shade = np.maximum(shade, shift(nol, k, min(k, 4)))
    keepred = red & ~(np.asarray(im(nol[..., 0] > .02).filter(ImageFilter.MaxFilter(3))) > 0)
    for i, f in enumerate(F):
        if i < 2: out.append(f); continue
        if i <= 26:
            dx, dy = MOVE[i]; n = np.full((H, W, 3), float(BLACK)); full = i >= 20
            if full:
                v = np.zeros((H, W, 1)); v[:, 140+dx:] = 1; n = n*(1-ab*v) + cb*ab*v
            A = shift(aa, dx, dy); n = n*(1-A) + shift(ca, dx, dy)*A; out.append(n); continue
        Lp = light(f, ref, ~sh); Ll = light(f, bare, oldfg & ~red)
        n = np.where(hole[..., None], clean*Lp, f); s = shade*.92*(~keepred[..., None]); n = n*(1-s) + n*.08*s
        fg = cb*(1-aa) + ca*aa; q = np.where(keepred[..., None], 0, np.maximum(aa*(rm == 0), ab)); n = n*(1-q) + np.clip(fg*Ll, 0, 255)*q; out.append(np.clip(n, 0, 255))
    return out
def pack(fr, q):
    """RGB frames -> Cinepak samples in the layout of the original (two strips, 4-byte aligned chunks, 12-byte frame header)"""
    raw = b"".join(np.clip(f+.5, 0, 255).astype("u1").tobytes() for f in fr); t = tempfile.mktemp(suffix=".avi")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "320x224", "-r", "15", "-i", "-", "-c:v", "cinepak", "-min_strips", "2", "-max_strips", "2", "-g", "35", "-q:v", str(q), t], input=raw, check=True)
    d = open(t, "rb").read(); os.remove(t); out = []; o = d.index(b"movi") + 4
    while len(out) < len(fr):
        cc, n = d[o:o+4], struct.unpack("<I", d[o+4:o+8])[0]
        if cc == b"00dc": out.append(d[o+8:o+8+n])
        o += 8 + n + (n & 1)
    return [relay(p) for p in out]
def relay(p):
    fl, ns = p[0], struct.unpack(">H", p[8:10])[0]; o = 10; body = b""; key = True
    for _ in range(ns):
        sid, sz = struct.unpack(">HH", p[o:o+4]); hd = p[o+4:o+12]; k = o + 12; c = b""; key &= sid == 0x1000
        while k < o + sz:
            cid, cs = struct.unpack(">HH", p[k:k+4]); x = p[k+4:k+cs]; x += bytes(-len(x) % 4); c += struct.pack(">HH", cid, len(x)+4) + x; k += cs
        body += struct.pack(">HH", sid, 12+len(c)) + hd + c; o += sz
    n = 12 + len(body); return bytes((fl,)) + (n-8).to_bytes(3, "big") + struct.pack(">HHH", W, H, ns) + b"\0\0" + body, key
def build(smp):
    d = open(SRC, "rb").read(); hl, E = load(d); out = bytearray(d[:hl]); body = bytearray(); v = 0
    for i, (o, s, t, u) in enumerate(E):
        if t == 0xffffffff: x = d[hl+o:hl+o+s]
        else: x, key = smp[v]; v += 1; t = (t & 0x7fffffff) | (0 if key else 0x80000000)
        out[0x40+16*i:0x50+16*i] = struct.pack(">4I", len(body), len(x), t, u); body += x
    return bytes(out + body)
def still(F):
    """The picture that replaces the movie on the title screen (OPEN.BG picture 3, 32 bits a pixel)"""
    d = open(R + "/work/source/files/IROIRO/OPEN_rlz/00_OPEN.BG", "rb").read(); r = pix.records(d)[3]; a = np.asarray(pix.decode(d, r)[0]).astype(float)
    n = np.clip(compose(F[:69] + [a])[69] + .5, 0, 255).astype("u1"); w = np.full((H, W, 4), 128, "u1"); w[..., 1:] = n[..., ::-1]
    same = (np.abs(n - a) < 1).all(-1); print("still title: %d of %d pixels unchanged" % (same.sum(), W*H)); return n, w.tobytes()
def main():
    F = frames(); N = compose(F); st, raw = still(F); sheet = Image.new("RGB", (W*4, H*4)); im = lambda a: Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    for k, i in enumerate((6, 14, 19, 21, 26, 30, 38, 69)): sheet.paste(im(F[i]), (k%4*W, k//4*2*H)); sheet.paste(im(N[i]), (k%4*W, (k//4*2+1)*H))
    os.makedirs(R + "/work/build", exist_ok=True); sheet.save(R + "/work/ui/title_logo.png"); im(N[69]).resize((W*4, H*4), 0).save(R + "/work/build/title_last.png"); im(st).resize((W*4, H*4), 0).save(R + "/work/build/title_still.png")
    open(R + "/work/build/title_still.bin", "wb").write(raw)
    if "--draw" in sys.argv: return
    d = open(SRC, "rb").read(); old = max(e[1] for e in load(d)[1] if e[2] != 0xffffffff)
    for q in (1, 2, 3, 4, 6, 8, 12, 16):
        s = pack(N, q); r = build(s); print("q", q, "size", len(r), "of", len(d), "largest frame", max(len(x) for x, _ in s), "of", old, "keys", sum(k for _, k in s))
        if len(r) <= len(d) and max(len(x) for x, _ in s) <= old: break
    else: raise ValueError("title movie too large")
    open(R + "/work/build/JSTITLE.CPK", "wb").write(r)
if __name__ == "__main__": main()
