"""Engine patches for J-SWAT: proportional briefing text, timed movie subtitles, radio-voice subtitles.
Adds code/data after 1.BIN (0x0607D000) and 2.BIN (0x0606EAC0) and redirects literal-pool pointers to it."""
import json, os, struct
from sh2asm import asm
import tr, vwf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = R + "/work/translation/en/"
FE, FE_X, FE_END = 0x06062000, 0x0607D000, 0x0609A000        # front end: load address, extension, end of free RAM
MI, MI_X, MI_END = 0x06062000, 0x0606EAC0, 0x06074000        # missions
FPS = 15
PUSH = "\n".join(" mov.l r%d,@-r15" % n for n in range(8, 15)) + "\n sts.l pr,@-r15\n sts.l macl,@-r15\n"
POP = " lds.l @r15+,macl\n lds.l @r15+,pr\n" + "\n".join(" mov.l @r15+,r%d" % n for n in range(14, 7, -1)) + "\n"
class Blob:
    def __init__(self, base): self.base = base; self.b = bytearray(); self.sym = {}
    def add(self, name, data, align=4):
        while len(self.b) % align: self.b.append(0)
        self.sym[name] = self.base + len(self.b); self.b += data; return self.sym[name]
def fonts(B, name, tag):
    b, off = vwf.blob(name); B.add("W" + tag, b); B.sym["G" + tag] = B.sym["W" + tag] + off
MOVIE_W = 304
def movie_lines(c):
    L = vwf.clean(c["en"]).split("\n")
    if len(L) == 1 and vwf.width(L[0], "sub") > MOVIE_W: L = vwf.balance(L[0], "sub", MOVIE_W)
    for l in L:
        if vwf.width(l, "sub") > MOVIE_W: raise ValueError("%s too wide: %s" % (c["id"], l))
    if len(L) > 2: raise ValueError(c["id"] + " needs more than 2 lines")
    return L
TALK_W = 272
def line2(B, l): return B.add("e%d" % len(B.b), l.encode("ascii") + b"\0", 1) if l else 0
def verdict_pages(r):
    """[(start in 1/60 s, line 1, line 2)]; a cue longer than two lines is split by length"""
    out = []; C = r["cues"]
    for i, (t, en) in enumerate(C):
        end = C[i+1][0] if i+1 < len(C) else r["dur"]; P = vwf.paginate(vwf.clean(en), "talk", TALK_W); n = sum(len(" ".join(p)) for p in P); k = 0
        for p in P: out.append((round((t + (end-t)*k/n)*60), p[0], p[1] if len(p) > 1 else "")); k += len(" ".join(p))
    return out
def front(orig):
    """1.BIN -> patched 1.BIN"""
    B = Blob(FE_X); fonts(B, "talk", "16"); fonts(B, "sub", "12")
    mv = tr.load("movies"); T = b""; seen = {}
    def line(l):
        if l not in seen: seen[l] = B.add("s%d" % len(seen), bytes(((320-vwf.width(l, "sub"))//2,)) + l.encode("ascii") + b"\0", 1)
        return seen[l]
    for k, cues in mv.items():
        q = b""; last = 0
        for c in cues:
            a, b = round(c["start"]*FPS), round(c["end"]*FPS)
            if not last <= a < b: raise ValueError("cue order " + c["id"])
            last = b; L = [line(l) for l in movie_lines(c)]
            q += struct.pack(">HHII", a, b, L[0], L[1] if len(L) > 1 else 0)
        p = B.add("cue_" + k, q + b"\xff\xff\xff\xff" + bytes(8))
        T += (k + ".CPK").encode("ascii")[:8] + struct.pack(">I", p)
    # commander's spoken verdict: pages of the talk font, drawn in the evaluation box while the clip plays
    vo = {r["id"]: r for r in tr.load("voice")}
    for k in ("BAD", "NORMAL", "GOOD"):
        q = b"".join(struct.pack(">3I", t, *[line2(B, x) for x in (a, b)]) for t, a, b in verdict_pages(vo["IROIRO/" + k])); B.add("ev" + k, q + b"\xff"*4)
    B.add("evctx", b"\0\x0b" + bytes(26) + b"\0\7" + bytes(34)); B.add("evst", bytes(12))
    B.add("movtab", T + bytes(12)); B.add("curcue", struct.pack(">4I", 0, 0, 0, 0)); B.add("code", b"")
    src = """
vwf_char:                       ; r4 = text context; draws up to two proportional glyphs, returns the new state
""" + PUSH + """ mov r4,r14
 mov #2,r13
 mov #0,r12
vc_next:
 mov #34,r0
 mov.w @(r0,r14),r1
 extu.w r1,r1
 mov.l @(20,r14),r2
 add r1,r2
 mov.b @r2,r3
 extu.b r3,r3
 mov #32,r2
 cmp/ge r2,r3
 bf vc_ctl
 mov #126,r2
 cmp/gt r2,r3
 bt vc_ctl
 add #1,r1
 mov.w r1,@(r0,r14)
 add #-32,r3
 mov.w @(28,r14),r0
 or #128,r0
 mov.w r0,@(28,r14)
 and #15,r0
 mov r0,r11
 mov r0,r10
 shll2 r10
 shll2 r10
 mov.l =W16,r0
 mov.b @(r0,r3),r2
 extu.b r2,r2
 mov.l r2,@-r15
 mov r3,r9
 shll2 r9
 shll2 r9
 shll r9
 mov.l =G16,r0
 add r0,r9
 mov.w @(24,r14),r0
 extu.w r0,r8
 mov.w @(26,r14),r0
 extu.w r0,r0
 mov.w =2880,r1
 mulu.w r1,r0
 sts macl,r7
 mov.l =0x06071EA8,r1
 add r1,r7
 mov #16,r6
vc_row:
 mov.w @r9+,r5
 shll16 r5
 mov r8,r4
vc_px:
 tst r5,r5
 bt vc_rend
 shll r5
 bf vc_skip
 mov r4,r0
 shlr r0
 bt vc_odd
 mov.b @(r0,r7),r3
 or r10,r3
 bra vc_skip
 mov.b r3,@(r0,r7)
vc_odd:
 mov.b @(r0,r7),r3
 or r11,r3
 mov.b r3,@(r0,r7)
vc_skip:
 bra vc_px
 add #1,r4
vc_rend:
 mov.w =144,r0
 add r0,r7
 dt r6
 bf vc_row
 mov.l @r15+,r2
 add r2,r8
 mov r8,r0
 mov.w r0,@(24,r14)
 mov #1,r12
 dt r13
 bf vc_next
vc_state:
 mov.b @(1,r14),r0
 extu.b r0,r0
""" + POP + """ rts
 nop
vc_ctl:
 tst r12,r12
 bf vc_state
 mov r14,r4
""" + POP + """ mov.l =0x0606D6AA,r0
 jmp @r0
 nop
 .pool

sub_open:                       ; r4 = movie file name, @r15 = &ctx.file; picks the cue list, then opens the file
 mov.l r5,@-r15
 mov.l r6,@-r15
 mov.l r7,@-r15
 mov.l =movtab,r5
so_next:
 mov.l @(8,r5),r0
 tst r0,r0
 bt so_set
 mov r4,r2
 mov r5,r3
 mov #8,r1
so_cmp:
 mov.b @r2+,r6
 mov.b @r3+,r7
 cmp/eq r6,r7
 bf so_no
 dt r1
 bf so_cmp
 bra so_set
 nop
so_no:
 bra so_next
 add #12,r5
so_set:
 mov.l @(12,r15),r1
 mov.l =0x060309BC,r2
 mov.l =curcue,r3
 cmp/eq r1,r2
 bt so_a
 add #8,r3
so_a:
 mov.l r0,@r3
 mov #1,r0
 mov.l r0,@(4,r3)
 mov.l @r15+,r7
 mov.l @r15+,r6
 mov.l @r15+,r5
 mov.l =0x0600447C,r0
 jmp @r0
 nop

sub_copy:                       ; called instead of the frame copy; r10 = &ctx[i]
 mov.l r4,@-r15
 mov.l r5,@-r15
 mov.l r6,@-r15
 mov.l r7,@-r15
""" + PUSH + """ mov.l @r10,r1
 mov.l @r1,r1
 mov #72,r0
 mov.l @(r0,r1),r9
 mov.l =0x060309B8,r2
 mov.l =curcue,r8
 cmp/eq r10,r2
 bt sc_a
 add #8,r8
sc_a:
 mov.l @r8,r4
 tst r4,r4
 bt sc_done
 mov #0,r5
 mov.l =0xffff,r1
sc_f:
 mov.w @r4,r0
 extu.w r0,r0
 cmp/eq r0,r1
 bt sc_e
 cmp/gt r9,r0
 bt sc_e
 mov.w @(2,r4),r0
 extu.w r0,r0
 cmp/gt r9,r0
 bf sc_n
 bra sc_e
 mov r4,r5
sc_n:
 bra sc_f
 add #12,r4
sc_e:
 mov.l @(4,r8),r0
 cmp/eq r0,r5
 bt sc_done
 mov.l r5,@(4,r8)
 mov r5,r14
 mov.l =0x260B8000+198*1280,r1  ; clear the lower letterbox bar
 mov.l =0x80000000,r2
 mov.w =26*320/4,r3
sc_clr:
 mov.l r2,@r1
 mov.l r2,@(4,r1)
 mov.l r2,@(8,r1)
 mov.l r2,@(12,r1)
 dt r3
 bf/s sc_clr
 add #16,r1
 tst r14,r14
 bt sc_done
 mov.l @(8,r14),r0
 tst r0,r0
 bf sc_two
 mov.l @(4,r14),r4
 mov.l =0x260B8000+205*1280,r5
 bsr sc_line
 nop
 bra sc_done
 nop
sc_two:
 mov.l @(4,r14),r4
 mov.l =0x260B8000+199*1280,r5
 bsr sc_line
 nop
 mov.l @(8,r14),r4
 mov.l =0x260B8000+211*1280,r5
 bsr sc_line
 nop
sc_done:
""" + POP + """ mov.l @r15+,r7
 mov.l @r15+,r6
 mov.l @r15+,r5
 mov.l @r15+,r4
 mov.l =0x06006600,r0
 jmp @r0
 nop
sc_line:                        ; r4 = {x, text, 0}, r5 = first pixel of the row
 mov.b @r4+,r0
 extu.b r0,r0
 shll2 r0
 add r0,r5
 mov.l =0x80ffffff,r13
sl_ch:
 mov.b @r4+,r3
 extu.b r3,r3
 tst r3,r3
 bt sl_end
 add #-32,r3
 mov.l =W12,r0
 mov.b @(r0,r3),r12
 extu.b r12,r12
 mov r3,r9
 shll r9
 add r3,r9
 shll2 r9
 shll r9                         ; 24 bytes per glyph
 mov.l =G12,r0
 add r0,r9
 mov #12,r6
 mov r5,r7
sl_row:
 mov.w @r9+,r2
 shll16 r2
 mov r7,r1
sl_px:
 tst r2,r2
 bt sl_re
 shll r2
 bf sl_sk
 mov.l r13,@r1
sl_sk:
 bra sl_px
 add #4,r1
sl_re:
 mov.w =1280,r0
 add r0,r7
 dt r6
 bf sl_row
 shll2 r12
 add r12,r5
 bra sl_ch
 nop
sl_end:
 rts
 nop
 .pool
"""
    src += """
ev_play:                        ; r5 = "BAD.AIF" / "NORMAL.AIF" / "GOOD.AIF": pick the pages, then play the clip
 mov.b @r5,r0
 mov.l =evBAD,r1
 cmp/eq #66,r0
 bt ep_s
 mov.l =evNORMAL,r1
 cmp/eq #78,r0
 bt ep_s
 mov.l =evGOOD,r1
ep_s:
 mov.l =evst,r2                  ; {pages, start vblank, shown page}
 mov.l r1,@r2
 mov.l =0x0605DE5C,r1
 mov.l @r1,r1
 mov.l r1,@(4,r2)
 mov #0,r0
 mov.l r0,@(8,r2)
 mov.l =0x06007A48,r0
 jmp @r0
 nop
ev_tick:                        ; every frame while the clip plays; T = 1 when it has ended
""" + PUSH + """ mov.l =evst,r14
 mov.l =0x0605DE5C,r1
 mov.l @r1,r1
 mov.l @(4,r14),r2
 sub r2,r1
 mov.l @r14,r4
 mov #0,r5
ev_f:
 mov.l @r4,r0
 cmp/hi r1,r0
 bt ev_e
 mov r4,r5
 bra ev_f
 add #12,r4
ev_e:
 tst r5,r5
 bt ev_x
 mov.l @(8,r14),r0
 cmp/eq r0,r5
 bt ev_d
 mov.l r5,@(8,r14)
 mov r5,r13
 mov.l =0x06071EA8,r4            ; clear the text buffer
 mov #0,r5
 mov.w =2304,r6
 mov.l =0x060053EC,r3
 jsr @r3
 nop
 mov.l =evctx,r12
 mov #0,r11
ev_l:
 mov.l @(4,r13),r2
 tst r2,r2
 bt ev_d
 mov.l r2,@(20,r12)
 mov r11,r0
 mov.w r0,@(26,r12)
 mov #0,r0
 mov.w r0,@(24,r12)
 mov #0,r1
 mov #34,r0
 mov.w r1,@(r0,r12)
ev_c:
 mov #34,r0
 mov.w @(r0,r12),r1
 mov.l @(20,r12),r2
 add r1,r2
 mov.b @r2,r3
 tst r3,r3
 bt ev_n
 bsr vwf_char
 mov r12,r4
 bra ev_c
 nop
ev_n:
 add #4,r13
 add #1,r11
 mov #2,r0
 cmp/eq r0,r11
 bf ev_l
ev_d:
 mov.l =evctx,r4                 ; the game's own text task: copies the buffer and shows the sprite
 mov.l =0x0606D288,r3
 jsr @r3
 nop
ev_x:
""" + POP + """ mov.l =0x06049500,r2
 mov.l @r2,r0
 rts
 tst r0,r0
 .pool
"""
    code, lab = asm(src, B.sym["code"], B.sym); B.b += code; lab = {**B.sym, **lab}
    if B.base + len(B.b) > FE_END: raise ValueError("front-end extension too large")
    out = bytearray(orig); out += bytes(FE_X - FE - len(out)); out += B.b
    lits(out, FE, orig, [(0x0606D4C4, 0x0606D6AA, lab["vwf_char"]), (0x06062DA8, 0x06006600, lab["sub_copy"]), (0x06062138, 0x0600447C, lab["sub_open"]), (0x06062330, 0x0600447C, lab["sub_open"]), (0x0606C344, 0x06007A48, lab["ev_play"]), (0x0606C350, 0x06049500, lab["ev_tick"])])
    o = 0x0606C2D0 - FE                                      # mov.l @r2,r0 -> jsr @r2 (the tst after it becomes the delay slot)
    if out[o-2:o+4] != bytes.fromhex("d22060222008"): raise ValueError("evaluation wait loop changed")
    out[o:o+2] = b"\x42\x0b"
    return bytes(out), lab
def lits(out, base, orig, L):
    for a, old, new in L:
        o = a - base; got = struct.unpack(">I", orig[o:o+4])[0]
        if got != old: raise ValueError("literal %08x is %08x, expected %08x" % (a, got, old))
        out[o:o+4] = struct.pack(">I", new)
# radio subtitles: box in the helmet picture (NBG1 8-bpp bitmap, 512 bytes per row)
BX, BY, BW, BH = 80, 196, 156, 24
VOICE_W = BW - 6
WHITE, BLACK = 254, 253
def voice_pages(r):
    """cues -> [(start vblank, line1, line2)], splitting long cues into two-line pages timed by length"""
    out = []; C = r["cues"]
    for i, (t, en) in enumerate(C):
        end = C[i+1][0] if i+1 < len(C) else r["dur"]
        P = vwf.paginate(vwf.clean(en), "sub", VOICE_W); n = sum(len(" ".join(p)) for p in P); s = 0
        for p in P:
            out.append((round((t + (end-t)*s/n)*60), p[0], p[1] if len(p) > 1 else "")); s += len(" ".join(p))
    return out
HOLD = 45       # vblanks a radio subtitle stays after its clip ends (short shouts stay readable)
MINV = 90
def mission(orig, bins):
    """2.BIN -> patched 2.BIN; bins = {1: JSWAT01.BIN, ...} used to tell the missions apart"""
    B = Blob(MI_X); fonts(B, "sub", "12"); vo = tr.load("voice"); seen = {}; recs = {}
    def line(l):
        if not l: return 0
        if l not in seen: seen[l] = B.add("s%d" % len(seen), bytes(((BW-vwf.width(l, "sub"))//2,)) + l.encode("ascii") + b"\0", 1) - MI_X
        return seen[l]
    tab = {m: {} for m in (1, 2, 3)}
    for r in vo:
        d, n = r["id"].split("/")
        if not d.startswith("IVENT") or not r["cues"] or int(n) > 999: continue
        P = voice_pages(r); dur = max(MINV, round(r["dur"]*60) + HOLD)
        q = struct.pack(">H", dur) + b"".join(struct.pack(">HHH", t, line(a), line(b)) for t, a, b in P) + b"\xff\xff"
        if q not in recs: recs[q] = B.add("r%d" % len(recs), q, 2) - MI_X
        tab[int(d[-1])][int(n)] = recs[q]
    N = max(max(t) for t in tab.values()) + 1
    for m, t in tab.items(): B.add("tab%d" % m, b"".join(struct.pack(">H", t.get(i, 0)) for i in range(N)))
    o = next(i for i in range(0x100, 0xC000, 4) if len({bins[m][i:i+4] for m in bins}) == 3)
    sg = {m: struct.unpack(">I", bins[m][o:o+4])[0] for m in bins}
    B.add("state", bytes(20)); B.add("save", b""); B.add("code", b"")
    S = dict(B.sym, NVOICE=N, sigaddr=0x06074000+o, sig1=sg[1], sig2=sg[2], base=MI_X)
    src = """
vs_spr:                         ; sprintf("%d.AIF") for the queued voice: @(4,r15) = number
 mov.l @(4,r15),r0
 sts.l pr,@-r15
 bsr vs_set
 mov #1,r1
 lds.l @r15+,pr
 mov.l =0x0600A3D8,r0
 jmp @r0
 nop
vs_play:                        ; direct play: r5 = "NNN.AIF"
 mov.l r5,@-r15
 mov.l r6,@-r15
 sts.l pr,@-r15
 mov #0,r0
vp_n:
 mov.b @r5+,r1
 add #-48,r1
 mov #9,r2
 cmp/hi r2,r1
 bt vp_e
 mov r0,r3
 shll2 r0
 add r3,r0
 shll r0
 bra vp_n
 add r1,r0
vp_e:
 bsr vs_set
 mov #0,r1
 lds.l @r15+,pr
 mov.l @r15+,r6
 mov.l @r15+,r5
 mov.l =0x06007A48,r0
 jmp @r0
 nop
vs_set:                         ; r0 = clip number, r1 = 1: a clip without text also ends the current subtitle
 mov.l =NVOICE,r2
 cmp/hs r2,r0
 bt vt_none
 mov.l =sigaddr,r2
 mov.l @r2,r2
 mov.l r4,@-r15
 mov.l =tab1,r4
 mov.l =sig1,r3
 cmp/eq r2,r3
 bt vt_t
 mov.l =tab2,r4
 mov.l =sig2,r3
 cmp/eq r2,r3
 bt vt_t
 mov.l =tab3,r4
vt_t:
 shll r0
 mov.w @(r0,r4),r0
 mov.l @r15+,r4
 extu.w r0,r0
 tst r0,r0
 bt vt_none
 mov.l =base,r2
 add r2,r0
 mov.l =state,r2
 mov.l r0,@r2
 mov #0,r0
 rts
 mov.l r0,@(4,r2)
vt_none:
 tst r1,r1
 bt vt_x
 mov.l =state,r2
 mov #0,r0
 mov.l r0,@r2
vt_x:
 rts
 nop
 .pool

vs_tick:                        ; per-frame sound tick + radio subtitle update
""" + PUSH + """ mov.l =0x06007718,r0
 jsr @r0
 nop
 mov.l r0,@-r15
 mov.l =state,r14                ; {record, elapsed, last vblank, shown cue}
 mov.l =0x0605DE5C,r1
 mov.l @r1,r1
 mov.l @(8,r14),r2
 mov.l r1,@(8,r14)
 sub r2,r1
 mov #8,r2
 cmp/hi r2,r1
 bf vk_d
 mov r2,r1
vk_d:
 mov.l @(4,r14),r7
 add r1,r7
 mov.l r7,@(4,r14)
 mov #0,r13                      ; r13 = cue to show
 mov.l @r14,r4
 tst r4,r4
 bt vk_apply
 mov.w @r4+,r0
 extu.w r0,r0
 cmp/ge r0,r7
 bf vk_find
 mov.l r13,@r14
 bra vk_apply
 nop
vk_find:
 mov.l =0xffff,r1
vk_f:
 mov.w @r4,r0
 extu.w r0,r0
 cmp/eq r0,r1
 bt vk_apply
 cmp/gt r7,r0
 bt vk_apply
 mov r4,r13
 bra vk_f
 add #6,r4
vk_apply:
 tst r13,r13
 bt vk_norm
 mov.l =0x0605B90C,r1            ; SGL copy of the NBG priorities: 0 = the scene has hidden the helmet layer
 mov.b @r1,r0
 tst r0,r0
 bf vk_norm
 mov.l =0x25F80018,r1            ; empty the helmet picture, then show its layer (box only) above the 3D view
 mov.l =0x55EEEEEE,r2
 mov.l r2,@r1
 mov.l =0x25E40000,r1
 mov.l =0x7000,r3
 mov #0,r2
vk_z:
 mov.l r2,@r1
 dt r3
 bf/s vk_z
 add #4,r1
 mov.l r2,@(12,r14)
 mov.l =0x0601300C,r8            ; slPriority(sprites, 6), slPriority(NBG1, 7)
 mov.w =0x100,r4
 jsr @r8
 mov #6,r5
 mov #8,r4
 jsr @r8
 mov #7,r5
vk_norm:
 mov.l @(12,r14),r0
 cmp/eq r0,r13
 bt vk_done
 mov.l =0x25F80018,r1            ; give the CPU access slots in bank B0
 mov.l =0x55EEEEEE,r2
 mov.l r2,@r1
 tst r0,r0
 bf vk_have
 bsr vk_copy                     ; nothing shown yet: keep the picture under the box
 mov #0,r6
vk_have:
 mov.l r13,@(12,r14)
 tst r13,r13
 bf vk_draw
 bsr vk_copy                     ; clip over: put the picture back
 mov #1,r6
 bra vk_done
 nop
vk_draw:
 mov.l =work,r1
 mov.l =0xFDFDFDFD,r2
 mov.w =BOXL,r3
vk_c:
 mov.l r2,@r1
 dt r3
 bf/s vk_c
 add #4,r1
 mov.w @(4,r13),r0
 extu.w r0,r0
 tst r0,r0
 bf vk_two
 mov.w @(2,r13),r0
 mov.l =work+6*BW,r5
 bsr vk_line
 extu.w r0,r4
 bra vk_put
 nop
vk_two:
 mov.w @(2,r13),r0
 mov.l =work,r5
 bsr vk_line
 extu.w r0,r4
 mov.w @(4,r13),r0
 mov.l =work+12*BW,r5
 bsr vk_line
 extu.w r0,r4
vk_put:
 mov.l =0x25F00A00+508,r1        ; palette entry 254 = white, 253 = black
 mov.w =0xffff,r2
 mov.w r2,@r1
 add #-2,r1
 mov.w =0x8000,r2
 mov.w r2,@r1
 bsr vk_copy
 mov #2,r6
vk_done:
 mov.l @r15+,r0
""" + POP + """ rts
 nop
 .pool
vk_copy:                        ; r6 = 0: screen -> save, 1: save -> screen, 2: work -> screen
 mov.l =VRAM,r1
 mov.l =save,r2
 mov r6,r0
 cmp/eq #2,r0
 bf vy_a
 mov.l =work,r2
vy_a:
 tst r6,r6
 mov.w =512-BW,r5
 mov #BH,r4
vy_r:
 mov #BW/4,r3
 bf vy_w
vy_l:
 mov.l @r1+,r0
 mov.l r0,@r2
 dt r3
 bf/s vy_l
 add #4,r2
 bra vy_n
 nop
vy_w:
 mov.l @r2+,r0
 mov.l r0,@r1
 dt r3
 bf/s vy_w
 add #4,r1
vy_n:
 add r5,r1
 dt r4
 bf/s vy_r
 tst r6,r6
 rts
 nop
vk_line:                        ; r4 = text offset, r5 = first byte of the row in the work box
 mov.l =base,r0
 add r0,r4
 mov.b @r4+,r0
 extu.b r0,r0
 add r0,r5
 mov #WHITE,r12
vl_ch:
 mov.b @r4+,r3
 extu.b r3,r3
 tst r3,r3
 bt vl_end
 add #-32,r3
 mov.l =W12,r0
 mov.b @(r0,r3),r11
 extu.b r11,r11
 mov r3,r9
 shll r9
 add r3,r9
 shll2 r9
 shll r9
 mov.l =G12,r0
 add r0,r9
 mov #12,r6
 mov r5,r7
vl_row:
 mov.w @r9+,r2
 shll16 r2
 mov r7,r1
vl_px:
 tst r2,r2
 bt vl_re
 shll r2
 bf vl_sk
 mov.b r12,@r1
vl_sk:
 bra vl_px
 add #1,r1
vl_re:
 mov.w =BW,r0
 add r0,r7
 dt r6
 bf vl_row
 bra vl_ch
 add r11,r5
vl_end:
 rts
 nop
 .pool
"""
    box = BW*BH; S.update(BW=BW, BH=BH, BOXL=box//4, WHITE=WHITE-256, VRAM=0x25E40000 + BY*512 + BX)
    del S["save"]; S["save"] = 0; S["work"] = 0
    code, _ = asm(src, S["code"], S)
    S["save"] = (S["code"] + len(code) + 3) & ~3; S["work"] = S["save"] + box
    code, lab = asm(src, S["code"], S); B.b += code
    while len(B.b) % 4: B.b.append(0)
    end = S["work"] + box          # save/work boxes are RAM only, not stored in the file
    if end > MI_END: raise ValueError("mission extension too large: %x" % end)
    out = bytearray(orig); out += bytes(MI_X - MI - len(out)); out += B.b
    t = lab["vs_tick"]
    lits(out, MI, orig, [(a, 0x06007718, t) for a in (0x06062E68, 0x0606330C, 0x06063488, 0x060635A0)])
    return bytes(out), {**S, **lab}, end
PLAY = {1: (0x1e8, 0x68c, 0x720), 2: (0x2a4, 0x5e8, 0x6e4), 3: (0x128, 0x4ec, 0x738, 0xa6c, 0xbc0, 0xe8c, 0xfd8, 0x1150, 0x17ac)}
def stage(m, orig, lab):
    out = bytearray(orig); lits(out, 0, orig, [(o, 0x06007A48, lab["vs_play"]) for o in PLAY[m]])
    if m == 3:      # hidden-door scene (06074000): request LO31/SP31/HI31 in the tick that starts 99.AIF, not one tick later. The four files are
        for o, a, b in ((0xEC, 0xA08E, 0xA026), (0xF4, 0xA08A, 0xA022)):      # interleaved; a drive that seeks fast passes their first sectors and the scene never ends
            if out[o:o+2] != struct.pack(">H", a): raise ValueError("hidden-door scene changed")
            out[o:o+2] = struct.pack(">H", b)       # bra 0607420c (return) -> bra 0607413c (next step)
    return bytes(out)
def main_bin(orig, lab):
    out = bytearray(orig); lits(out, 0x06004000, orig, [(0x060078D8, 0x0600A3D8, lab["vs_spr"])]); return bytes(out)
if __name__ == "__main__":
    F = R + "/work/source/files/"; rd = lambda n: open(F + n, "rb").read()
    f, l = front(rd("1.BIN")); print("1.BIN", len(rd("1.BIN")), "->", len(f), "ends %08x of %08x" % (FE+len(f), FE_END), {k: hex(l[k]) for k in ("vwf_char", "sub_open", "sub_copy", "curcue")})
    bins = {m: rd("JSWAT0%d.BIN" % m) for m in (1, 2, 3)}
    g, l, e = mission(rd("2.BIN"), bins); print("2.BIN", len(rd("2.BIN")), "->", len(g), "ram end %08x of %08x" % (e, MI_END), {k: hex(l[k]) for k in ("vs_tick", "vs_spr", "vs_play", "state", "save", "work", "sigaddr")})
    for m in bins: stage(m, bins[m], l)
    main_bin(rd("0.BIN"), l)
