"""Scripted headless Ymir runs (silent, no window).
CLI: emu.py IMAGE [--load STATE] [--sheet OUT.png] CMD...
CMD: "step N [BTN..]" | "tap BTN [N]" | "shot NAME" | "save NAME" | "load NAME" | "debug ..." | "dump ADDR SIZE FILE" | "every N COUNT NAME [BTN]"
States live in work/emu/states, screenshots in work/emu/shots. Boot settings: Japanese 1.01 IPL."""
import subprocess, sys, os, json, shutil, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.environ.get("YMIR_HEADLESS", r"E:\Projects\Ymir\out\ymir-headless.exe")
BIOS = os.environ.get("YMIR_BIOS", os.path.join(os.environ.get("APPDATA", ""), r"StrikerX3\Ymir\roms\ipl\Bios Saturn 1.01 (J) [!].bin"))
JP = glob.glob(R + "/Tokuso*.cue")[0]
class Emu:
    def __init__(s, image=JP, load=None):
        s.p = subprocess.Popen([RUN, "--bios", BIOS, "--disc", image, "--stdio"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        s.shots = []; s.read()
        if load: s.load(load)
    def read(s):
        l = s.p.stdout.readline()
        if not l: raise RuntimeError("runner closed")
        l = l.strip()
        if l.startswith("error "): raise RuntimeError(l)
        w = l.split(" ", 2)
        s.frame = int(w[1]) if len(w) > 1 and w[1].isdigit() else 0
        return json.loads(w[2]) if len(w) > 2 else {}
    def cmd(s, c): s.p.stdin.write(c + "\n"); s.p.stdin.flush(); return s.read()
    def step(s, n=1, *b): return s.cmd(" ".join(["step", str(n), *b]))
    def tap(s, b, wait=15): s.step(5, *b.split("+")); return s.step(wait)
    def shot(s, name):
        f = name if os.path.isabs(name) else R + "/work/emu/shots/" + name + ".png"; f = os.path.abspath(f)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if os.path.exists(f): os.remove(f)
        s.cmd("screenshot " + f); s.shots.append(f); return f
    def state(s, n): return os.path.abspath(n if os.path.isabs(n) else R + "/work/emu/states/" + n + ".ymh")
    def save(s, n):
        f = s.state(n)
        if os.path.exists(f): os.remove(f)
        return s.cmd("save " + f)
    def load(s, n): return s.cmd("load " + s.state(n))
    def debug(s, c): return s.cmd("debug " + c)
    def mem(s, a, n):
        o = b""
        while n: k = min(n, 4096); r = s.debug("read %08X %d" % (a, k)); o += bytes.fromhex(hexfield(r)); a += k; n -= k
        return o
    def poke(s, a, b):
        for i in range(0, len(b), 1024): s.debug("write %08X %s" % (a+i, b[i:i+1024].hex()))
    def quit(s):
        try: s.p.stdin.write("quit\n"); s.p.stdin.flush(); s.p.wait(10)
        except Exception: s.p.kill()
def hexfield(r): return r["data"].replace(" ", "")
def sheet(fs, out, cols=4):
    from PIL import Image, ImageDraw
    ims = [Image.open(f).convert("RGB") for f in fs]; w = max(i.width for i in ims); h = max(i.height for i in ims) + 12
    S = Image.new("RGB", (w*min(cols, len(ims)), h*((len(ims)+cols-1)//cols))); d = ImageDraw.Draw(S)
    for i, (f, im) in enumerate(zip(fs, ims)): S.paste(im, (i%cols*w, i//cols*h+12)); d.text((i%cols*w, i//cols*h), os.path.basename(f)[:-4], fill=(255,255,0))
    S.save(out)
if __name__ == "__main__":
    a = sys.argv[1:]; img = a.pop(0); img = JP if img == "jp" else img; ld = sh = None
    while a and a[0].startswith("--"):
        k = a.pop(0); v = a.pop(0)
        if k == "--load": ld = v
        if k == "--sheet": sh = v
    e = Emu(img, ld)
    try:
        for c in a:
            w = c.split()
            if w[0] == "tap": e.tap(w[1], int(w[2]) if len(w) > 2 else 15)
            elif w[0] == "shot": e.shot(w[1])
            elif w[0] in ("save", "load"): getattr(e, w[0])(w[1])
            elif w[0] == "dump": open(w[3], "wb").write(e.mem(int(w[1], 16), int(w[2], 0)))
            elif w[0] == "every":
                for i in range(int(w[2])):
                    if len(w) > 4: e.tap(w[4], int(w[1])-5)
                    else: e.step(int(w[1]))
                    e.shot("%s_%03d" % (w[3], i))
            else:
                r = e.cmd(c)
                if w[0] == "debug": print(json.dumps(r))
        if sh: sheet(e.shots, R + "/work/emu/shots/" + sh + ".png" if "/" not in sh else sh)
    finally: e.quit()
