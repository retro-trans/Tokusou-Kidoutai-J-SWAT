"""vdump.py IMAGE STATE: dump VDP2 VRAM/CRAM/registers + VDP1 VRAM + work RAM of a checkpoint to work/emu/ram/STATE.*"""
import sys
from emu import Emu, JP, R
i, st = sys.argv[1:3]; e = Emu(JP if i == "jp" else i, st); b = R+"/work/emu/ram/"+st
for ext, a, n in (("vram", 0x25E00000, 0x80000), ("cram", 0x25F00000, 0x1000), ("regs", 0x25F80000, 0x120), ("vdp1", 0x25C00000, 0x80000), ("hi", 0x06000000, 0x100000), ("lo", 0x200000, 0x100000)):
    open(b+"."+ext, "wb").write(e.mem(a, n))
e.quit()
