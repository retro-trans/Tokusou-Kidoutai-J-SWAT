"""Find runs of Shift-JIS text in a file. usage: scan_sjis.py FILE... [-m MIN]"""
import sys
def runs(b, minc=3):
    i=0;n=len(b)
    while i<n:
        s=i;k=0;jp=0
        while i<n:
            c=b[i]
            if (0x81<=c<=0x9f or 0xe0<=c<=0xea) and i+1<n and (0x40<=b[i+1]<=0x7e or 0x80<=b[i+1]<=0xfc):
                try: b[i:i+2].decode('cp932')
                except UnicodeDecodeError: break
                k+=1;jp+=c in(0x82,0x83);i+=2
            elif 0x20<=c<0x7f or c in(10,13,9): i+=1
            else: break
        if k>=minc and jp*3>=k and i<n and b[i]==0: yield s,b[s:i]
        i+=1
if __name__=='__main__':
    tot=0
    for f in sys.argv[1:]:
        b=open(f,'rb').read(); r=list(runs(b)); tot+=len(r)
        if r: print(f, len(r), sum(len(x[1]) for x in r))
        if len(sys.argv)==2:
            for o,t in r: print(f'{o:07x} {t.decode("cp932")!r}')
    print(tot)
