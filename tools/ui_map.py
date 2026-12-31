"""Labelled UI screenshots.  ui_map.py  reads work/ui/ui_map.json (screen -> elements with id, x, y, w, h, source) and draws the
boxes and ids over work/ui/screens/<screen>.png -> work/ui/labelled/<screen>.png (3x). Coordinates are native 320x224 pixels."""
import json, os
from PIL import Image, ImageDraw
U = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/work/ui/"
def main():
    os.makedirs(U + "labelled", exist_ok=True); M = json.load(open(U + "ui_map.json", encoding="utf-8")); n = 0
    for s, E in M.items():
        a = Image.open(U + "screens/" + s + ".png").convert("RGB").resize((960, 672), 0); S = Image.new("RGB", (1300, 672), (30, 30, 30)); S.paste(a, (0, 0)); D = ImageDraw.Draw(S)
        for i, e in enumerate(E["elements"]):
            assert 0 <= e["x"] and e["x"]+e["w"] <= 320 and 0 <= e["y"] and e["y"]+e["h"] <= 224, (s, e["id"])
            c = [(255, 80, 80), (80, 255, 80), (90, 160, 255), (255, 220, 0), (255, 100, 255), (0, 230, 230)][i % 6]
            D.rectangle((e["x"]*3, e["y"]*3, (e["x"]+e["w"])*3-1, (e["y"]+e["h"])*3-1), outline=c, width=2); D.text((e["x"]*3+3, e["y"]*3+2), str(i+1), fill=c)
            D.text((968, 8+i*30), "%d  %s" % (i+1, e["id"]), fill=c); D.text((984, 20+i*30), "x%d y%d %dx%d  %s" % (e["x"], e["y"], e["w"], e["h"], e["source"]), fill=(200, 200, 200)); n += 1
        S.save(U + "labelled/" + s + ".png")
    print(len(M), "screens,", n, "elements")
if __name__ == "__main__": main()
