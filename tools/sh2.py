"""SH-2 disassembler with literal-pool annotation.
sh2.py FILE BASE START [COUNT]   disassemble; sh2.py FILE BASE xref VALUE   find literals/addresses.
0.BIN loads at 06004000."""
import sys, struct
def s8(x): return x-256 if x & 128 else x
def s12(x): return x-4096 if x & 2048 else x
def dis(op, pc, rd):
    n = op>>8&15; m = op>>4&15; d = op&15; i = op&255; t = op>>12
    R = "r%d" % n; M = "r%d" % m
    if t == 0:
        k = op & 0xff
        z = {0x02:"stc sr,%s",0x12:"stc gbr,%s",0x22:"stc vbr,%s",0x03:"bsrf %s",0x23:"braf %s",0x29:"movt %s",0x0a:"sts mach,%s",0x1a:"sts macl,%s",0x2a:"sts pr,%s"}
        if k in z: return z[k] % R
        if op in (8,9,11,0x18,0x19,0x1b,0x28,0x2b): return {8:"clrt",9:"nop",11:"rts",0x18:"sett",0x19:"div0u",0x1b:"sleep",0x28:"clrmac",0x2b:"rte"}[op]
        z = {4:"mov.b %s,@(r0,%s)",5:"mov.w %s,@(r0,%s)",6:"mov.l %s,@(r0,%s)",7:"mul.l %s,%s"}
        if d in z: return z[d] % (M, R)
        z = {12:"mov.b @(r0,%s),%s",13:"mov.w @(r0,%s),%s",14:"mov.l @(r0,%s),%s",15:"mac.l @%s+,@%s+"}
        if d in z: return z[d] % (M, R)
    if t == 1: return "mov.l %s,@(%d,%s)" % (M, d*4, R)
    if t == 2:
        z = ["mov.b %s,@%s","mov.w %s,@%s","mov.l %s,@%s",None,"mov.b %s,@-%s","mov.w %s,@-%s","mov.l %s,@-%s","div0s %s,%s","tst %s,%s","and %s,%s","xor %s,%s","or %s,%s","cmp/str %s,%s","xtrct %s,%s","mulu.w %s,%s","muls.w %s,%s"][d]
        if z: return z % (M, R)
    if t == 3:
        z = ["cmp/eq","","cmp/hs","cmp/ge","div1","dmulu.l","cmp/hi","cmp/gt","sub","","subc","subv","add","dmuls.l","addc","addv"][d]
        if z: return "%s %s,%s" % (z, M, R)
    if t == 4:
        k = op & 0xff
        z = {0x00:"shll",0x01:"shlr",0x04:"rotl",0x05:"rotr",0x10:"dt",0x11:"cmp/pz",0x15:"cmp/pl",0x20:"shal",0x21:"shar",0x24:"rotcl",0x25:"rotcr",0x08:"shll2",0x09:"shlr2",0x18:"shll8",0x19:"shlr8",0x28:"shll16",0x29:"shlr16"}
        if k in z: return z[k]+" "+R
        z = {0x0b:"jsr @%s",0x2b:"jmp @%s",0x1b:"tas.b @%s",0x22:"sts.l pr,@-%s",0x02:"sts.l mach,@-%s",0x12:"sts.l macl,@-%s",0x26:"lds.l @%s+,pr",0x06:"lds.l @%s+,mach",0x16:"lds.l @%s+,macl",0x2a:"lds %s,pr",0x0a:"lds %s,mach",0x1a:"lds %s,macl",0x0e:"ldc %s,sr",0x1e:"ldc %s,gbr",0x2e:"ldc %s,vbr",0x07:"ldc.l @%s+,sr",0x03:"stc.l sr,@-%s",0x13:"stc.l gbr,@-%s",0x17:"ldc.l @%s+,gbr"}
        if k in z: return z[k] % R
        if d == 15: return "mac.w @%s+,@%s+" % (M, R)
    if t == 5: return "mov.l @(%d,%s),%s" % (d*4, M, R)
    if t == 6:
        return ["mov.b @%s,%s","mov.w @%s,%s","mov.l @%s,%s","mov %s,%s","mov.b @%s+,%s","mov.w @%s+,%s","mov.l @%s+,%s","not %s,%s","swap.b %s,%s","swap.w %s,%s","negc %s,%s","neg %s,%s","extu.b %s,%s","extu.w %s,%s","exts.b %s,%s","exts.w %s,%s"][d] % (M, R)
    if t == 7: return "add #%d,%s" % (s8(i), R)
    if t == 8:
        if n == 0: return "mov.b r0,@(%d,%s)" % (d, M)
        if n == 1: return "mov.w r0,@(%d,%s)" % (d*2, M)
        if n == 4: return "mov.b @(%d,%s),r0" % (d, M)
        if n == 5: return "mov.w @(%d,%s),r0" % (d*2, M)
        if n == 8: return "cmp/eq #%d,r0" % s8(i)
        if n in (9, 11, 13, 15): return "%s %08x" % ({9:"bt",11:"bf",13:"bt/s",15:"bf/s"}[n], pc+4+s8(i)*2)
    if t == 9: a = pc+4+i*2; v = rd(a, 2); return "mov.w @%08x,%s ; =%s" % (a, R, "?" if v is None else hex(v))
    if t in (10, 11): return "%s %08x" % ("bra" if t == 10 else "bsr", pc+4+s12(op&4095)*2)
    if t == 12:
        z = ["mov.b r0,@(%d,gbr)","mov.w r0,@(%d,gbr)","mov.l r0,@(%d,gbr)","trapa #%d","mov.b @(%d,gbr),r0","mov.w @(%d,gbr),r0","mov.l @(%d,gbr),r0","mova %08x,r0","tst #%d,r0","and #%d,r0","xor #%d,r0","or #%d,r0","tst.b #%d,@(r0,gbr)","and.b #%d,@(r0,gbr)","xor.b #%d,@(r0,gbr)","or.b #%d,@(r0,gbr)"][n]
        v = i * [1,2,4,1,1,2,4,1,1,1,1,1,1,1,1,1][n]
        if n == 7: v = (pc & ~3) + 4 + i*4
        return z % v
    if t == 13: a = (pc & ~3) + 4 + i*4; v = rd(a, 4); return "mov.l @%08x,%s ; =%s" % (a, R, "?" if v is None else "%08x" % v)
    if t == 14: return "mov #%d,%s" % (s8(i), R)
    return ".word %04x" % op
class Bin:
    def __init__(s, f, base): s.d = open(f, "rb").read(); s.b = base
    def rd(s, a, n):
        o = a - s.b
        return int.from_bytes(s.d[o:o+n], "big") if 0 <= o <= len(s.d)-n else None
    def text(s, v):
        o = v - s.b
        if 0 <= o < len(s.d):
            t = s.d[o:o+24].split(b"\0")[0]
            if len(t) >= 3 and all(32 <= c < 127 for c in t): return ' "%s"' % t.decode()
        return ""
    def dis(s, a, n):
        lit = set()
        for q in range((a-1024) & ~1, a+2*n, 2):
            op = s.rd(q, 2)
            if op is None: continue
            if op >> 12 == 13: v = (q & ~3)+4+(op & 255)*4; lit |= {v, v+2}
            if op >> 12 == 9: lit.add(q+4+(op & 255)*2)
        end = a+2*n
        while a < end:
            op = s.rd(a, 2)
            if op is None: break
            if a in lit: a += 2; continue
            t = dis(op, a, s.rd)
            if "; =" in t and "mov.l" in t and "?" not in t: t += s.text(int(t.split("=")[1], 16))
            yield a, op, t; a += 2
    def xref(s, v):
        out = []
        k = v.to_bytes(4, "big"); i = s.d.find(k)
        while i >= 0:
            if i % 2 == 0:
                users = []
                for o in range(max(0, i-1024) & ~1, i, 2):
                    op = int.from_bytes(s.d[o:o+2], "big")
                    if op >> 12 == 13 and ((s.b+o) & ~3)+4+(op & 255)*4 == s.b+i: users.append(s.b+o)
                out.append((s.b+i, users))
            i = s.d.find(k, i+1)
        for o in range(0, len(s.d)-1, 2):
            op = int.from_bytes(s.d[o:o+2], "big")
            if op >> 12 == 11 and s.b+o+4+s12(op & 4095)*2 == v: out.append(("bsr", [s.b+o]))
        return out
if __name__ == "__main__":
    b = Bin(sys.argv[1], int(sys.argv[2], 16))
    if sys.argv[3] == "xref":
        for v in sys.argv[4:]:
            print(v, [(x if isinstance(x, str) else hex(x), [hex(u) for u in us]) for x, us in b.xref(int(v, 16))])
    else:
        for a, op, t in b.dis(int(sys.argv[3], 16), int(sys.argv[4], 0) if len(sys.argv) > 4 else 60): print("%08x %04x %s" % (a, op, t))
