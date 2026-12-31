"""ramdump.py IMAGE STATE [FRAMES]: dump high and low work RAM of a checkpoint to work/emu/ram/STATE.{hi,lo}"""
import sys
from emu import Emu, JP, R
i, st = sys.argv[1:3]
e = Emu(JP if i == "jp" else i, st)
if len(sys.argv) > 3: e.step(int(sys.argv[3]))
open(R+"/work/emu/ram/%s.hi" % st, "wb").write(e.mem(0x06000000, 0x100000)); open(R+"/work/emu/ram/%s.lo" % st, "wb").write(e.mem(0x200000, 0x100000)); print(e.debug("regs")); e.quit()
