"""filmsheet.py CLIP [STEP_SECONDS] [START] [END]: contact sheet of a movie at 15 fps with times, to work/source/sheets/film_CLIP.png"""
import sys, glob, os
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
c = sys.argv[1]; st = float(sys.argv[2]) if len(sys.argv) > 2 else 4; a = float(sys.argv[3]) if len(sys.argv) > 3 else 0; b = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9
fs = sorted(glob.glob(R + "/work/source/film/%s-*.jpg" % c)); t = a; ims = []
while t*15 < len(fs) and t <= b: ims.append((t, Image.open(fs[int(t*15)]).resize((240, 129 if "STAFF" not in c and c not in ("E","L01","L02","JSTITLE") else 168)))); t += st
W = 8; h = ims[0][1].height + 12
S = Image.new("RGB", (W*242, (len(ims)+W-1)//W*h)); d = ImageDraw.Draw(S)
for i, (t, im) in enumerate(ims): S.paste(im, (i%W*242, i//W*h+12)); d.text((i%W*242, i//W*h), "%.1f" % t, fill=(255,255,0))
S.save(R + "/work/source/sheets/film_%s.png" % c); print(S.size)
