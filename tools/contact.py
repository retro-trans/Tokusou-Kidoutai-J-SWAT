"""Contact sheet: contact.py OUT.png [-c COLS] [-s SCALE] IMG..."""
import sys, os
from PIL import Image, ImageDraw
a = sys.argv[1:]; out = a.pop(0); cols = 4; sc = 1
while a[0] in ("-c", "-s"):
    k = a.pop(0); v = int(a.pop(0))
    if k == "-c": cols = v
    else: sc = v
ims = [(os.path.basename(p)[:-4].split("__")[-1], Image.open(p).convert("RGB")) for p in a]
ims = [(n, i.resize((i.width*sc, i.height*sc), 0)) for n, i in ims]
rows = [ims[i:i+cols] for i in range(0, len(ims), cols)]
W = max(sum(max(i.width, 70)+6 for _, i in r) for r in rows); H = sum(max(i.height for _, i in r)+16 for r in rows)
S = Image.new("RGB", (W, H), (60, 0, 90)); d = ImageDraw.Draw(S); y = 0
for r in rows:
    x = 0
    for n, i in r: d.text((x, y), n, fill=(255, 255, 0)); S.paste(i, (x, y+12)); x += max(i.width, 70)+6
    y += max(i.height for _, i in r)+16
S.save(out); print(S.size)
