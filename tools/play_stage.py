"""play_stage.py STAGE SCORE: fresh boot -> stage 1-3 -> forced end of the mission -> evaluation; SCORE -1 = failed, 70 = rank C, 95 = rank B.
Writes a contact sheet to work/emu/shots and state n_vSTAGE_SCORE. Stage and score are poked into RAM; everything else is played with the pad."""
import sys; sys.path.insert(0,'tools')
from emu import *
import check_movies as c, struct
m=int(sys.argv[1]); sc=int(sys.argv[2]); t='v%d_%d'%(m,sc); sig=open(R+'/work/source/files/2.BIN','rb').read(64)
e=Emu(c.EN); e.step(1750); e.tap('Start',120); e.tap('Start',400); e.tap('Start',520); e.tap('Start',90); e.tap('Start',400)
if m>1: e.poke(0x0602c0ec,bytes([m]))
e.tap('Start',500); n=0
for i in range(70):
    e.tap('Start' if i%2 else 'C',60)
    if i%3==0 and e.mem(0x06062000,64)==sig: n+=1
    if n>3: break
e.step(120)
if e.mem(0x0602c102,2)!=b'\0\0': pass
for k in range(3):
    e.poke(0x0602c102,b'\0\0'); e.step(20)
    if e.mem(0x0602c114,2)==b'\xfc\x18': break
    e.tap('Start',20)
print(m,sc,'ended',e.mem(0x0602c114,2).hex()); 
if sc>=0:
    for i in range(12): e.poke(0x0602c110,struct.pack('>3h',0,0,sc)); e.step(20)
sig1=open(R+'/work/source/files/1.BIN','rb').read(64)
for i in range(60):
    if e.mem(0x06062000,64)==sig1: break
    e.step(10); 
    if sc>=0: e.poke(0x0602c110,struct.pack('>3h',0,0,sc))
for i in range(24): e.step(60); e.shot(t+'_%02d'%i)
e.save('n_'+t); sheet(e.shots,R+'/work/emu/shots/%s.png'%t,6); e.quit()
