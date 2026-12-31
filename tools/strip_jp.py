"""Write the committable copies of the translation (IDs, times and English only):  strip_jp.py
work/translation/en/*.json -> *.en.json. Fails if Japanese script text is left in an English field."""
import glob, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); JP = re.compile("[\u3041-\u30fa\u3400-\u9fff\uff66-\uff9d]"); bad = 0
def strip(o):
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if k != "jp"}
    return [strip(x) for x in o] if isinstance(o, list) else o
for p in sorted(glob.glob(R + "/work/translation/*/*.json")):
    if p.endswith(".en.json"): continue
    s = json.dumps(strip(json.load(open(p, encoding="utf-8"))), ensure_ascii=False, indent=0)
    if JP.search(s): print("Japanese left in", p, JP.search(s).start()); bad += 1; continue
    open(p[:-5] + ".en.json", "w", encoding="utf-8").write(s); print(os.path.basename(p)[:-5] + ".en.json", len(s))
sys.exit(bad > 0)
