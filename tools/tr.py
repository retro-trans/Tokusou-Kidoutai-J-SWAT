"""Reads the translation: tr.load("script") -> work/translation/en/script.json (working file with the Japanese beside the English, never committed)
if it is there, otherwise script.en.json (the committed copy: IDs, times and English)."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/work/translation/en/"
def load(n):
    p = D + n + ".json"
    return json.load(open(p if os.path.exists(p) else D + n + ".en.json", encoding="utf-8"))
