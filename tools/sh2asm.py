"""Small two-pass SH-2 assembler for the engine patches.
asm(source, base, symbols) -> (bytes, labels). Syntax: one instruction per line, `label:`, comments with ';',
`mov.l =value,rN` / `mov.w =value,rN` use a literal pool flushed at `.pool` (and at the end), directives
.long a,b / .word / .byte / .ascii "x" / .align n / .space n / .equ name,value. Expressions may use labels, + - * ( )."""
import re, struct
class AsmError(Exception): pass
RR = {"mov":0x6003,"mov.b@":0x6000,"add":0x300C,"sub":0x3008,"and":0x2009,"or":0x200B,"xor":0x200A,"tst":0x2008,"cmp/eq":0x3000,"cmp/hs":0x3002,"cmp/ge":0x3003,"cmp/hi":0x3006,"cmp/gt":0x3007,"cmp/str":0x200C,
      "extu.b":0x600C,"extu.w":0x600D,"exts.b":0x600E,"exts.w":0x600F,"swap.b":0x6008,"swap.w":0x6009,"neg":0x600B,"not":0x6007,"mul.l":0x0007,"mulu.w":0x200E,"muls.w":0x200F,"xtrct":0x200D}
R1 = {"shll":0x4000,"shlr":0x4001,"dt":0x4010,"cmp/pz":0x4011,"cmp/pl":0x4015,"shal":0x4020,"shar":0x4021,"rotl":0x4004,"rotr":0x4005,"rotcl":0x4024,"rotcr":0x4025,"shll2":0x4008,"shlr2":0x4009,"shll8":0x4018,"shlr8":0x4019,"shll16":0x4028,"shlr16":0x4029,"movt":0x0029}
N0 = {"nop":9,"rts":0xB,"clrt":8,"sett":0x18,"rte":0x2B}
SZ = {"b":0,"w":1,"l":2}
def split(s):
    o = []; d = 0; c = ""
    for ch in s:
        if ch == "(": d += 1
        if ch == ")": d -= 1
        if ch == "," and d == 0: o.append(c.strip()); c = ""
        else: c += ch
    if c.strip(): o.append(c.strip())
    return o
def asm(src, base, sym=None):
    sym = dict(sym or {}); lab = {}
    def ev(x, strict=True):
        try: return int(eval(x, {"__builtins__": {}}, {**sym, **lab}))
        except NameError:
            if strict: raise AsmError("undefined: " + x)
            return 0
    def rn(x):
        m = re.fullmatch(r"r(\d+)", x)
        return int(m[1]) if m and int(m[1]) < 16 else None
    for final in (0, 1):
        out = bytearray(); pool = []; fix = []
        def pc(): return base + len(out)
        def flush():
            for sz in (2, 1):
                items = [p for p in pool if p[0] == sz]
                if not items: continue
                while len(out) % (4 if sz == 2 else 2): out.extend(b"\0\x09")
                seen = {}
                for _, ex, at, reg in items:
                    if ex not in seen:
                        seen[ex] = pc(); v = ev(ex, final)
                        out.extend(struct.pack(">I", v & 0xffffffff) if sz == 2 else struct.pack(">H", v & 0xffff))
                    t = seen[ex]
                    d = (t - (((base+at) & ~3) + 4)) // 4 if sz == 2 else (t - (base+at) - 4) // 2
                    if final and not 0 <= d < 256: raise AsmError("literal out of range " + ex)
                    out[at:at+2] = struct.pack(">H", (0xD000 if sz == 2 else 0x9000) | reg << 8 | d & 255)
            pool.clear()
        def e(v): out.extend(struct.pack(">H", v & 0xffff))
        for ln, line in enumerate(src.split("\n"), 1):
            line = line.split(";")[0].strip()
            m = re.match(r"([A-Za-z_]\w*):\s*(.*)", line)
            if m:
                if not final and m[1] in lab: raise AsmError("duplicate label " + m[1])
                lab[m[1]] = pc(); line = m[2]
            if not line: continue
            p = line.split(None, 1); op = p[0]; a = split(p[1]) if len(p) > 1 and op != ".ascii" else []
            try:
                if op == ".equ": sym[a[0]] = ev(a[1]); continue
                if op == ".long": out.extend(b"".join(struct.pack(">I", ev(x, final) & 0xffffffff) for x in a)); continue
                if op == ".word": out.extend(b"".join(struct.pack(">H", ev(x, final) & 0xffff) for x in a)); continue
                if op == ".byte": out.extend(bytes(ev(x, final) & 255 for x in a)); continue
                if op == ".ascii": out.extend(eval(p[1]).encode("latin1")); continue
                if op == ".space": out.extend(bytes(ev(a[0]))); continue
                if op == ".align":
                    while pc() % ev(a[0]): out.append(0)
                    continue
                if op == ".pool": flush(); continue
                if pc() & 1: raise AsmError("odd address")
                if op in N0: e(N0[op]); continue
                if op in ("bt", "bf", "bt/s", "bf/s", "bra", "bsr"):
                    d = (ev(a[0], final) - pc() - 4) // 2
                    if op in ("bra", "bsr"):
                        if final and not -2048 <= d < 2048: raise AsmError("branch range")
                        e((0xA000 if op == "bra" else 0xB000) | d & 0xfff)
                    else:
                        if final and not -128 <= d < 128: raise AsmError("branch range")
                        e({"bt":0x8900,"bf":0x8B00,"bt/s":0x8D00,"bf/s":0x8F00}[op] | d & 255)
                    continue
                if op in ("jsr", "jmp"): e((0x400B if op == "jsr" else 0x402B) | rn(a[0][1:]) << 8); continue
                if op == "mova": d = (ev(a[0], final) - ((pc() & ~3) + 4)) // 4; e(0xC700 | d & 255); continue
                if op in ("sts", "sts.l", "lds", "lds.l", "stc", "stc.l", "ldc", "ldc.l"):
                    S = {"mach":0,"macl":1,"pr":2}; C = {"sr":0,"gbr":1,"vbr":2}
                    if op == "sts": e(0x000A | S[a[0]] << 4 | rn(a[1]) << 8)
                    elif op == "sts.l": e(0x4002 | S[a[0]] << 4 | rn(a[1][2:]) << 8)
                    elif op == "lds": e(0x400A | S[a[1]] << 4 | rn(a[0]) << 8)
                    elif op == "lds.l": e(0x4006 | S[a[1]] << 4 | rn(a[0][1:-1]) << 8)
                    elif op == "stc": e(0x0002 | C[a[0]] << 4 | rn(a[1]) << 8)
                    elif op == "ldc": e(0x400E | C[a[1]] << 4 | rn(a[0]) << 8)
                    else: raise AsmError(op)
                    continue
                if op in R1: e(R1[op] | rn(a[0]) << 8); continue
                if len(a) == 2 and a[0].startswith("#"):
                    v = ev(a[0][1:], final); n = rn(a[1])
                    if op in ("mov", "add"):
                        if final and not -128 <= v < 128: raise AsmError("imm8")
                        e((0xE000 if op == "mov" else 0x7000) | n << 8 | v & 255); continue
                    z = {"and":0xC900,"or":0xCB00,"xor":0xCA00,"tst":0xC800,"cmp/eq":0x8800}[op]
                    if n != 0 or final and not (-128 <= v < 256): raise AsmError("r0 imm")
                    e(z | v & 255); continue
                if op in RR and rn(a[0]) is not None and rn(a[1]) is not None: e(RR[op] | rn(a[1]) << 8 | rn(a[0]) << 4); continue
                if op.startswith("mov."):
                    s = SZ[op[4]]; x, y = a
                    if x.startswith("="):
                        if s == 0: raise AsmError("byte literal")
                        pool.append((s, x[1:], len(out), rn(y))); e(0); continue
                    if rn(x) is None:        # load
                        n = rn(y)
                        if re.fullmatch(r"@r\d+", x): e(0x6000 | s | n << 8 | rn(x[1:]) << 4); continue
                        if re.fullmatch(r"@r\d+\+", x): e(0x6004 | s | n << 8 | rn(x[1:-1]) << 4); continue
                        m = re.fullmatch(r"@\((.+),(r\d+)\)", x)
                        b = rn(m[2])
                        if m[1].strip() == "r0": e(0x000C | s | n << 8 | b << 4); continue
                        d = ev(m[1]); q = d >> s
                        if d & ((1 << s)-1) or not 0 <= q < 16: raise AsmError("disp")
                        if s == 2: e(0x5000 | n << 8 | b << 4 | q); continue
                        if n: raise AsmError("needs r0")
                        e((0x8400 if s == 0 else 0x8500) | b << 4 | q); continue
                    n = rn(x)
                    if re.fullmatch(r"@r\d+", y): e(0x2000 | s | rn(y[1:]) << 8 | n << 4); continue
                    if re.fullmatch(r"@-r\d+", y): e(0x2004 | s | rn(y[2:]) << 8 | n << 4); continue
                    m = re.fullmatch(r"@\((.+),(r\d+)\)", y); b = rn(m[2])
                    if m[1].strip() == "r0": e(0x0004 | s | b << 8 | n << 4); continue
                    d = ev(m[1]); q = d >> s
                    if d & ((1 << s)-1) or not 0 <= q < 16: raise AsmError("disp")
                    if s == 2: e(0x1000 | b << 8 | n << 4 | q); continue
                    if n: raise AsmError("needs r0")
                    e((0x8000 if s == 0 else 0x8100) | b << 4 | q); continue
                raise AsmError("unknown instruction")
            except (AsmError, KeyError, TypeError, ValueError, SyntaxError) as ex: raise AsmError("line %d: %s  (%s)" % (ln, line, ex))
        flush()
    return bytes(out), lab
if __name__ == "__main__":
    # self-test: disassemble known game code, reassemble it, compare
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from sh2 import dis
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work", "source", "files", "0.BIN")
    d = open(f, "rb").read(); ok = bad = skip = 0
    for i in range(0x100, 0x20000, 2):
        op = struct.unpack(">H", d[i:i+2])[0]; pc = 0x6004000 + i
        if op >> 12 in (9, 13) or op & 0xFF00 == 0xC700: continue
        t = dis(op, pc, lambda *_: 0)
        if not t or t.startswith("."): skip += 1; continue
        t = re.sub(r"\b0?([0-9a-f]{8})\b", r"0x\1", t)
        try: b, _ = asm(t, pc)
        except AsmError as e: skip += 1; continue
        if b[:2] == d[i:i+2]: ok += 1
        else: bad += 1; print(hex(pc), hex(op), t, b.hex()) if bad < 10 else None
    print("round trip ok", ok, "bad", bad, "not covered", skip)
