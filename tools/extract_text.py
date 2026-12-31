"""Extract briefing/evaluation text (event tables) with stable IDs and source hashes.
extract_text.py -> work/source/text/script.jp.json   (Japanese, never committed)
Each table is 65536 bytes with one message at 0x8000: 00, text (Shift-JIS, 0A = new line), 01 01."""
import glob, hashlib, json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0, R + "/tools")
from rlz import entries, unlz
def tables():
    for a in ("BRIF.RLZ", "LASTTBL.RLZ"):
        d = open(R + "/work/source/files/IROIRO/" + a, "rb").read()
        for k, (o, c, s, nm) in enumerate(entries(d)):
            if nm.endswith("IVENT.TBL"): yield a, k, nm, unlz(d[o+20:], s)[0]
def message(t):
    i = 0x8000; assert t[i] == 0, "message start"; j = t.index(b"\1\1", i); return t[i+1:j]
def main():
    os.makedirs(R + "/work/source/text", exist_ok=True); out = []
    for a, k, nm, t in tables():
        m = message(t)
        out.append(dict(id=nm.replace("_IVENT.TBL","").replace("IVENT.TBL",""), archive=a, entry=k, file=nm, offset=0x8000, bytes=len(m), sha=hashlib.sha1(m).hexdigest()[:12], jp=m.decode("cp932")))
    json.dump(out, open(R + "/work/source/text/script.jp.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out
if __name__ == "__main__":
    for r in main(): print(r["id"], r["file"], r["bytes"], repr(r["jp"][:60]))
