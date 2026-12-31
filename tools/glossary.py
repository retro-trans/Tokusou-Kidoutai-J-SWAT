"""glossary.py  -> check every translated line against work/glossary/glossary.json (wrong spellings, assumed gender, untranslated text)"""
import json, os, re, sys
import tr
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = R + "/work/translation/en/"
WRONG = {r"\bJ ?SWAT\b": "J-SWAT", r"Hand ?gunners?\b(?!')": "Handgunner's", r"\bHaban\b|\bHavann?a\b": "Havan", r"Kawagami|Kawakami Heavy Industry\b": "Kawakami Heavy Industries", r"Vehigle|Snype": "Beagle / Garden Snipe", r"Armoured": "Armored", r"\bcriminals\b|\bculprits?\b": "suspect"}
def lines():
    for r in tr.load("script"):
        for i, p in enumerate(r["en"]): yield "%s/p%d" % (r["id"], i+1), p
    for k, c in tr.load("movies").items():
        for r in c: yield r["id"], r["en"]
    for r in tr.load("voice"):
        for i, (t, s) in enumerate(r.get("cues") or []): yield "%s/c%d" % (r["id"], i+1), s
    def walk(o, p):
        if isinstance(o, str): yield p, o
        elif isinstance(o, (list, dict)):
            for k, v in (o.items() if isinstance(o, dict) else enumerate(o)): yield from walk(v, "%s/%s" % (p, k))
    yield from walk(tr.load("images"), "img")
if __name__ == "__main__":
    n = bad = 0
    for i, s in lines():
        n += 1; f = [v for k, v in WRONG.items() if re.search(k, s)]
        if re.search(r"\b(he|she|him|her|his|hers)\b", s, re.I): f.append("assumes a gender")
        if re.search("[\u3041-\u30fa\u3400-\u9fff]", s): f.append("Japanese left")
        if re.search(r"  |\s$|^\s", s): f.append("stray space")
        if f: bad += 1; print(i, "|", s, "|", f)
    print("%d lines checked, %d flagged" % (n, bad)); sys.exit(bad > 0)
